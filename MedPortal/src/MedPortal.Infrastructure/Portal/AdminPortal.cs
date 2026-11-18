using FluentValidation;
using MedPortal.Application.Identity;
using MedPortal.Application.Portal;
using MedPortal.Domain;
using MedPortal.Infrastructure.Identity;
using MedPortal.Infrastructure.Persistence;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;
using Npgsql;

namespace MedPortal.Infrastructure.Portal;

internal sealed class AdminPortal(PortalDbContext db, PortalData data, UserManager<PortalUser> accounts,
    AccountProvisioner provisioner, IValidator<ScheduleSlot> slots) : IAdminPortal
{
    public async Task<AdminHome> HomeAsync(CancellationToken ct)
    {
        var now = data.Now;
        return new AdminHome(await db.Users.CountAsync(ct), await db.Doctors.CountAsync(ct),
            await db.ScheduleSlots.CountAsync(s => s.StartsAt > now && s.IsOpen, ct),
            await db.AuditEvents.CountAsync(ct));
    }

    public async Task<IReadOnlyList<UserView>> UsersAsync(string? search, CancellationToken ct)
    {
        var until = data.Now.AddYears(1);
        var term = search?.Trim().ToUpperInvariant();
        var rows = await (from user in db.Users.AsNoTracking()
                          join membership in db.UserRoles on user.Id equals membership.UserId
                          join role in db.Roles on membership.RoleId equals role.Id
                          where term == null || term == "" || user.NormalizedEmail!.Contains(term)
                          orderby user.Email
                          select new UserView(user.Id, user.Email ?? "", role.Name ?? "",
                              user.EmailConfirmed, user.TwoFactorEnabled, (user.LockoutEnd ?? DateTimeOffset.MinValue) > until))
            .ToListAsync(ct);
        return rows;
    }

    public async Task SetSuspendedAsync(Guid admin, Guid id, bool suspended, CancellationToken ct)
    {
        var user = await accounts.FindByIdAsync(id.ToString());
        if (user is null || await accounts.IsInRoleAsync(user, PortalRoles.Admin))
            throw await data.DenyAsync(admin, AuditAction.ChangeAccess, AuditResource.Account, id, ct);
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        if (!(await accounts.SetLockoutEndDateAsync(user, suspended ? DateTimeOffset.MaxValue : null)).Succeeded ||
            !(await accounts.UpdateSecurityStampAsync(user)).Succeeded)
            throw new PortalIssue("Не удалось обновить доступ. Обновите страницу.");

        if (suspended && await db.Doctors.SingleOrDefaultAsync(d => d.Id == id, ct) is { } doctor)
            doctor.IsBookable = false;
        data.Audit(admin, AuditAction.ChangeAccess, AuditResource.Account, id);
        await db.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);
    }

    public async Task<IReadOnlyList<DoctorView>> DoctorsAsync(CancellationToken ct) =>
        await (from doctor in db.Doctors.AsNoTracking()
               join specialty in db.Specialties on doctor.SpecialtyId equals specialty.Id
               orderby doctor.DisplayName
               select new DoctorView(doctor.Id, doctor.DisplayName, specialty.Name, doctor.IsBookable))
            .ToListAsync(ct);

    public async Task AddDoctorAsync(Guid admin, string email, string name, string specialty, CancellationToken ct)
    {
        if (!AccountEmail.IsValid(email) || name is not { Length: > 0 and <= 160 } ||
            specialty is not { Length: > 0 and <= 120 })
            throw new PortalIssue("Укажите корректную почту, имя до 160 символов и специальность до 120 символов.");

        var result = await provisioner.InviteStaffAsync(email, PortalRoles.Doctor, name, specialty, ct, admin);
        if (!result.Succeeded)
            throw new PortalIssue("Не удалось создать аккаунт врача. Проверьте, свободен ли адрес.");
    }

    public async Task SetBookableAsync(Guid admin, Guid doctor, bool bookable, CancellationToken ct)
    {
        var row = await db.Doctors.SingleOrDefaultAsync(d => d.Id == doctor, ct);
        if (row is null)
            throw await data.DenyAsync(admin, AuditAction.Update, AuditResource.Account, doctor, ct);

        if (bookable)
        {
            var user = await accounts.FindByIdAsync(doctor.ToString());
            if (user is null || !user.EmailConfirmed || !user.TwoFactorEnabled || await accounts.IsLockedOutAsync(user))
                throw new PortalIssue("Врач должен подтвердить почту и подключить 2FA перед открытием записи.");
        }
        row.IsBookable = bookable;
        data.Audit(admin, AuditAction.Update, AuditResource.Account, doctor);
        await db.SaveChangesAsync(ct);
    }

    public async Task<IReadOnlyList<SlotView>> ScheduleAsync(Guid? doctor, CancellationToken ct)
    {
        var since = data.Now.AddDays(-7);
        return await (from slot in db.ScheduleSlots.AsNoTracking()
                      join profile in db.Doctors on slot.DoctorId equals profile.Id
                      join field in db.Specialties on profile.SpecialtyId equals field.Id
                      where (doctor == null || slot.DoctorId == doctor) && slot.EndsAt >= since
                      orderby slot.StartsAt
                      select new SlotView(slot.Id, slot.DoctorId, profile.DisplayName, field.Name,
                          slot.StartsAt, slot.EndsAt, slot.IsOpen, db.Appointments.Any(a =>
                              a.SlotId == slot.Id && a.Status != AppointmentStatus.Cancelled)))
            .ToListAsync(ct);
    }

    public async Task AddSlotAsync(Guid admin, Guid doctor, DateTimeOffset start, DateTimeOffset end, CancellationToken ct)
    {
        var now = data.Now;
        var slot = new ScheduleSlot { DoctorId = doctor, StartsAt = start, EndsAt = end };
        await PortalData.ValidateAsync(slots, slot, ct);
        if (start <= now || end - start > TimeSpan.FromHours(8))
            throw new PortalIssue("Слот должен начинаться в будущем и длиться до 8 часов.");
        if (!await db.Doctors.AnyAsync(d => d.Id == doctor, ct))
            throw await data.DenyAsync(admin, AuditAction.Create, AuditResource.Schedule, doctor, ct);

        db.ScheduleSlots.Add(slot);
        data.Audit(admin, AuditAction.Create, AuditResource.Schedule, slot.Id);
        try
        {
            await db.SaveChangesAsync(ct);
        }
        catch (DbUpdateException ex) when (ex.InnerException is PostgresException
            { SqlState: PostgresErrorCodes.ExclusionViolation, ConstraintName: "EX_ScheduleSlots_Doctor_Time" })
        {
            db.ChangeTracker.Clear();
            throw new PortalIssue("Это время пересекается с существующим слотом врача.");
        }
    }

    public async Task SetOpenAsync(Guid admin, Guid id, bool open, CancellationToken ct)
    {
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        var slot = await data.LockSlotAsync(id, ct);
        if (slot is null)
        {
            await transaction.RollbackAsync(ct);
            throw await data.DenyAsync(admin, AuditAction.Update, AuditResource.Schedule, id, ct);
        }
        if (slot.StartsAt <= data.Now)
            throw new PortalIssue("Можно менять только предстоящие слоты.");
        if (!open && await db.Appointments.AnyAsync(a => a.SlotId == id && a.Status != AppointmentStatus.Cancelled, ct))
            throw new PortalIssue("На этот слот уже есть запись.");

        slot.IsOpen = open;
        data.Audit(admin, AuditAction.Update, AuditResource.Schedule, id);
        await db.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);
    }

    public async Task<IReadOnlyList<AuditView>> AuditAsync(Guid admin, AuditResource? resource, AuditOutcome? outcome,
        CancellationToken ct)
    {
        var rows = await (from item in db.AuditEvents.AsNoTracking()
                          join user in db.Users.AsNoTracking() on item.ActorId equals user.Id
                          where (resource == null || item.Resource == resource) &&
                                (outcome == null || item.Outcome == outcome)
                          orderby item.OccurredAt descending, item.Id
                          select new AuditView(item.OccurredAt, user.Email ?? "", item.Action, item.Resource,
                              item.Outcome, item.PatientId, item.ResourceId))
            .Take(250).ToListAsync(ct);
        data.Audit(admin, AuditAction.Read, AuditResource.AuditLog, null);
        await db.SaveChangesAsync(ct);
        return rows;
    }
}
