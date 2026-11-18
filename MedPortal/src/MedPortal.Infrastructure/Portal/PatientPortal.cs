using MedPortal.Application.Portal;
using MedPortal.Domain;
using MedPortal.Infrastructure.Persistence;
using Microsoft.EntityFrameworkCore;
using Npgsql;

namespace MedPortal.Infrastructure.Portal;

internal sealed class PatientPortal(PortalDbContext db, PortalData data, AttachmentAccess attachments) : IPatientPortal
{
    public async Task<PatientHome> HomeAsync(Guid patient, CancellationToken ct)
    {
        var now = data.Now;
        var upcoming = await data.Owners.Where(x => x.Appointment.PatientId == patient &&
                x.Appointment.Status == AppointmentStatus.Booked && x.Slot.EndsAt > now)
            .OrderBy(x => x.Slot.StartsAt).Take(3).ToListAsync(ct);
        var encounters = data.EncountersFor(patient);
        var labs = await data.LabsAsync(encounters, 3, ct);
        var prescriptions = await data.PrescriptionsAsync(encounters, true, 4, ct);
        data.Audit(patient, AuditAction.Read, AuditResource.Appointment, null, patient);
        data.Audit(patient, AuditAction.Read, AuditResource.LabReport, null, patient);
        data.Audit(patient, AuditAction.Read, AuditResource.Prescription, null, patient);
        await db.SaveChangesAsync(ct);
        return new PatientHome(upcoming.Select(x => data.Appointment(x)).ToArray(), labs, prescriptions);
    }

    public async Task<IReadOnlyList<Choice>> SpecialtiesAsync(CancellationToken ct) =>
        await db.Specialties.AsNoTracking()
            .Where(s => db.Doctors.Any(d => d.SpecialtyId == s.Id && d.IsBookable))
            .OrderBy(s => s.Name).Select(s => new Choice(s.Id, s.Name)).ToListAsync(ct);

    public async Task<IReadOnlyList<Choice>> DoctorsAsync(Guid? specialty, CancellationToken ct) =>
        await db.Doctors.AsNoTracking().Where(d => d.IsBookable && (specialty == null || d.SpecialtyId == specialty))
            .OrderBy(d => d.DisplayName).Select(d => new Choice(d.Id, d.DisplayName)).ToListAsync(ct);

    public async Task<IReadOnlyList<SlotView>> AvailableAsync(Guid? specialty, Guid? doctor, CancellationToken ct)
    {
        var now = data.Now;
        return await (from slot in db.ScheduleSlots.AsNoTracking()
                      join clinician in db.Doctors.AsNoTracking() on slot.DoctorId equals clinician.Id
                      join field in db.Specialties.AsNoTracking() on clinician.SpecialtyId equals field.Id
                      where slot.IsOpen && slot.StartsAt > now && clinician.IsBookable
                          && (specialty == null || field.Id == specialty)
                          && (doctor == null || clinician.Id == doctor)
                          && !db.Appointments.Any(a => a.SlotId == slot.Id && a.Status != AppointmentStatus.Cancelled)
                      orderby slot.StartsAt
                      select new SlotView(slot.Id, clinician.Id, clinician.DisplayName, field.Name,
                          slot.StartsAt, slot.EndsAt, slot.IsOpen, false))
            .Take(100).ToListAsync(ct);
    }

    public async Task BookAsync(Guid patient, Guid slot, CancellationToken ct)
    {
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        // Serialize bookings for the same patient, then coordinate with admin changes on the slot.
        var profiles = await db.Patients.FromSqlInterpolated($"""
            SELECT * FROM "Patients" WHERE "Id" = {patient} FOR UPDATE
            """).ToListAsync(ct);
        if (profiles.Count == 0)
            throw PortalIssue.Missing();

        var current = await data.LockSlotAsync(slot, ct);
        if (current is null || !current.IsOpen || current.StartsAt <= data.Now ||
            !await db.Doctors.AnyAsync(d => d.Id == current.DoctorId && d.IsBookable, ct) ||
            await db.Appointments.AnyAsync(a => a.SlotId == slot && a.Status != AppointmentStatus.Cancelled, ct))
            throw new PortalIssue("Это время уже недоступно. Выберите другой слот.");

        var overlaps = await data.Owners.AnyAsync(x => x.Appointment.PatientId == patient &&
            x.Appointment.Status == AppointmentStatus.Booked &&
            current.StartsAt < x.Slot.EndsAt && x.Slot.StartsAt < current.EndsAt, ct);
        if (overlaps)
            throw new PortalIssue("В это время у вас уже есть приём.");

        var appointment = new Appointment { SlotId = slot, PatientId = patient, BookedAt = data.Now };
        db.Appointments.Add(appointment);
        data.Audit(patient, AuditAction.Create, AuditResource.Appointment, appointment.Id, patient);
        try
        {
            await db.SaveChangesAsync(ct);
            await transaction.CommitAsync(ct);
        }
        catch (DbUpdateException ex) when (ex.InnerException is PostgresException
            { SqlState: PostgresErrorCodes.UniqueViolation, ConstraintName: "IX_Appointments_SlotId" })
        {
            db.ChangeTracker.Clear();
            throw new PortalIssue("Это время уже занято. Выберите другой слот.");
        }
    }

    public async Task CancelAsync(Guid patient, Guid appointment, CancellationToken ct)
    {
        var visit = await data.Owners.SingleOrDefaultAsync(x => x.Appointment.Id == appointment &&
            x.Appointment.PatientId == patient, ct);
        if (visit is null)
            throw await data.DenyAsync(patient, AuditAction.Update, AuditResource.Appointment, appointment, ct);
        if (visit.Slot.StartsAt <= data.Now || visit.Appointment.Status != AppointmentStatus.Booked)
            throw new PortalIssue("Отменить можно только предстоящий приём.");

        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        var changed = await db.Appointments.Where(a => a.Id == appointment && a.Status == AppointmentStatus.Booked)
            .ExecuteUpdateAsync(update => update.SetProperty(a => a.Status, AppointmentStatus.Cancelled), ct);
        if (changed == 0)
            throw new PortalIssue("Статус приёма изменился. Обновите страницу.");
        data.Audit(patient, AuditAction.Update, AuditResource.Appointment, appointment, patient);
        await db.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);
    }

    public async Task<IReadOnlyList<AppointmentView>> AppointmentsAsync(Guid patient, CancellationToken ct)
    {
        var now = data.Now;
        var rows = await data.Owners.Where(x => x.Appointment.PatientId == patient)
            .OrderByDescending(x => x.Appointment.Status == AppointmentStatus.Booked && x.Slot.EndsAt > now)
            .ThenByDescending(x => x.Slot.StartsAt).ToListAsync(ct);
        data.Audit(patient, AuditAction.Read, AuditResource.Appointment, null, patient);
        await db.SaveChangesAsync(ct);
        return rows.Select(x => data.Appointment(x)).ToArray();
    }

    public async Task<IReadOnlyList<EncounterView>> RecordAsync(Guid patient, CancellationToken ct)
    {
        var rows = await (from visit in data.EncountersFor(patient)
                          join owner in data.Owners on visit.AppointmentId equals owner.Appointment.Id
                          orderby owner.Slot.StartsAt descending
                          select new { Visit = visit, Owner = owner }).ToListAsync(ct);
        var result = await data.EncounterViewsAsync(rows.Select(x => (x.Visit, data.Appointment(x.Owner))).ToArray(), ct);
        data.Audit(patient, AuditAction.Read, AuditResource.PatientRecord, patient, patient);
        await db.SaveChangesAsync(ct);
        return result;
    }

    public async Task<IReadOnlyList<LabView>> LabsAsync(Guid patient, CancellationToken ct)
    {
        var result = await data.LabsAsync(data.EncountersFor(patient), int.MaxValue, ct);
        data.Audit(patient, AuditAction.Read, AuditResource.LabReport, null, patient);
        await db.SaveChangesAsync(ct);
        return result;
    }

    public async Task<IReadOnlyList<PrescriptionView>> PrescriptionsAsync(Guid patient, CancellationToken ct)
    {
        var result = await data.PrescriptionsAsync(data.EncountersFor(patient), false, int.MaxValue, ct);
        data.Audit(patient, AuditAction.Read, AuditResource.Prescription, null, patient);
        await db.SaveChangesAsync(ct);
        return result;
    }

    public Task<AttachmentDownload> DownloadAsync(Guid patient, Guid attachment, CancellationToken ct) =>
        attachments.DownloadAsync(patient, false, attachment, ct);
}
