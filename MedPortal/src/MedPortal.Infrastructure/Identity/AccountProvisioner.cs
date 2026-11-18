using System.Text.Json;
using MedPortal.Application.Identity;
using MedPortal.Application.Privacy;
using MedPortal.Domain;
using MedPortal.Infrastructure.Persistence;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;
using Npgsql;

namespace MedPortal.Infrastructure.Identity;

public sealed class AccountProvisioner(
    PortalDbContext db, UserManager<PortalUser> users, IClinicalDataProtector protector)
{
    public Task<IdentityResult> RegisterPatientAsync(Registration registration, CancellationToken cancellationToken)
    {
        var email = registration.Email.Trim();
        var profile = new PatientProfile(registration.GivenName.Trim(), registration.FamilyName.Trim(), null);
        return CreateAsync(email, registration.Password, PortalRoles.Patient, async user =>
        {
            var ciphertext = protector.Protect(ClinicalFields.PatientProfile, user.Id,
                JsonSerializer.SerializeToUtf8Bytes(profile));
            db.Patients.Add(new Patient { Id = user.Id, ProfileCiphertext = ciphertext });
            await db.SaveChangesAsync(cancellationToken);
        }, cancellationToken);
    }

    public Task<IdentityResult> InviteStaffAsync(string email, string role, string? name, string? specialty,
        CancellationToken cancellationToken, Guid? actor = null) =>
        CreateAsync(email, null, role, async user =>
        {
            if (role != PortalRoles.Doctor)
                return;

            var field = await db.Specialties.SingleOrDefaultAsync(s => s.Name == specialty, cancellationToken);
            if (field is null)
            {
                field = new Specialty { Name = specialty! };
                db.Specialties.Add(field);
            }

            db.Doctors.Add(new Doctor
            {
                Id = user.Id,
                SpecialtyId = field.Id,
                DisplayName = name!,
                IsBookable = false
            });
            if (actor is { } admin)
                db.AuditEvents.Add(new AuditEvent
                {
                    ActorId = admin, ResourceId = user.Id, Action = AuditAction.Create,
                    Resource = AuditResource.Account, Outcome = AuditOutcome.Allowed,
                    OccurredAt = DateTimeOffset.UtcNow
                });
            await db.SaveChangesAsync(cancellationToken);
        }, cancellationToken);

    private async Task<IdentityResult> CreateAsync(string email, string? password, string role,
        Func<PortalUser, Task> addProfile, CancellationToken cancellationToken)
    {
        await using var transaction = db.Database.CurrentTransaction is null
            ? await db.Database.BeginTransactionAsync(cancellationToken) : null;
        var user = new PortalUser { Id = Guid.NewGuid(), UserName = email, Email = email };
        try
        {
            var result = password is null ? await users.CreateAsync(user) : await users.CreateAsync(user, password);
            if (!result.Succeeded)
                return result;

            result = await users.AddToRoleAsync(user, role);
            if (!result.Succeeded)
                return result;

            await addProfile(user);
            if (transaction is not null)
                await transaction.CommitAsync(cancellationToken);
            return IdentityResult.Success;
        }
        catch (DbUpdateException ex) when (ex.InnerException is PostgresException
            { SqlState: PostgresErrorCodes.UniqueViolation, ConstraintName: "UserNameIndex" })
        {
            return IdentityResult.Failed(users.ErrorDescriber.DuplicateEmail(email));
        }
        catch (DbUpdateException ex) when (ex.InnerException is PostgresException
            { SqlState: PostgresErrorCodes.UniqueViolation, ConstraintName: "IX_Specialties_Name" })
        {
            return IdentityResult.Failed(new IdentityError { Code = "SpecialtyChanged" });
        }
    }
}
