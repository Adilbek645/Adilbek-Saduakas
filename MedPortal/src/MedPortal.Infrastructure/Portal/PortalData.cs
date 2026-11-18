using System.Text.Json;
using FluentValidation;
using MedPortal.Application.Portal;
using MedPortal.Application.Privacy;
using MedPortal.Domain;
using MedPortal.Infrastructure.Persistence;
using Microsoft.EntityFrameworkCore;

namespace MedPortal.Infrastructure.Portal;

internal sealed class PortalData(PortalDbContext db, IClinicalDataProtector protector, TimeProvider clock)
{
    public DateTimeOffset Now => clock.GetUtcNow();

    public byte[] Write<T>(string field, Guid id, T value) =>
        protector.Protect(field, id, JsonSerializer.SerializeToUtf8Bytes(value));

    public T Read<T>(string field, Guid id, byte[] encrypted) =>
        JsonSerializer.Deserialize<T>(protector.Unprotect(field, id, encrypted))
        ?? throw new InvalidOperationException("Stored clinical data is missing.");

    public byte[] ProtectAttachment(Guid id, byte[] bytes) =>
        protector.Protect(ClinicalFields.AttachmentContent, id, bytes);

    public AttachmentDownload Download(MedicalAttachment attachment)
    {
        var metadata = Read<AttachmentMetadata>(ClinicalFields.AttachmentMetadata, attachment.Id,
            attachment.MetadataCiphertext);
        return new AttachmentDownload(metadata.FileName, metadata.ContentType,
            protector.Unprotect(ClinicalFields.AttachmentContent, attachment.Id, attachment.ContentCiphertext));
    }

    public void Audit(Guid actor, AuditAction action, AuditResource resource, Guid? target,
        Guid? patient = null, AuditOutcome outcome = AuditOutcome.Allowed) =>
        db.AuditEvents.Add(new AuditEvent
        {
            ActorId = actor, Action = action, Resource = resource,
            ResourceId = target, PatientId = patient, Outcome = outcome, OccurredAt = Now
        });

    public async Task<PortalIssue> DenyAsync(Guid actor, AuditAction action, AuditResource resource,
        Guid target, CancellationToken ct)
    {
        Audit(actor, action, resource, target, outcome: AuditOutcome.Denied);
        await db.SaveChangesAsync(ct);
        return PortalIssue.Missing();
    }

    public IQueryable<VisitOwner> Owners =>
        from appointment in db.Appointments.AsNoTracking()
        join slot in db.ScheduleSlots.AsNoTracking() on appointment.SlotId equals slot.Id
        join doctor in db.Doctors.AsNoTracking() on slot.DoctorId equals doctor.Id
        join specialty in db.Specialties.AsNoTracking() on doctor.SpecialtyId equals specialty.Id
        select new VisitOwner
        {
            Appointment = appointment, Slot = slot,
            DoctorName = doctor.DisplayName, SpecialtyName = specialty.Name
        };

    public IQueryable<Encounter> EncountersFor(Guid patient) =>
        from encounter in db.Encounters.AsNoTracking()
        join appointment in db.Appointments.AsNoTracking() on encounter.AppointmentId equals appointment.Id
        where appointment.PatientId == patient
        select encounter;

    public AppointmentView Appointment(VisitOwner owner, string? patientName = null) =>
        new(owner.Appointment.Id, patientName ?? owner.DoctorName, owner.SpecialtyName,
            owner.Slot.StartsAt, owner.Slot.EndsAt, owner.Appointment.Status);

    public async Task<Dictionary<Guid, string>> PatientNamesAsync(IEnumerable<Guid> ids, CancellationToken ct)
    {
        var identifiers = ids.Distinct().ToArray();
        var profiles = await db.Patients.AsNoTracking().Where(p => identifiers.Contains(p.Id)).ToListAsync(ct);
        return profiles.ToDictionary(p => p.Id, p =>
        {
            var name = Read<PatientProfile>(ClinicalFields.PatientProfile, p.Id, p.ProfileCiphertext);
            return $"{name.GivenName} {name.FamilyName}";
        });
    }

    public async Task<IReadOnlyList<EncounterView>> EncounterViewsAsync(
        IReadOnlyList<(Encounter Record, AppointmentView Appointment)> visits, CancellationToken ct)
    {
        var ids = visits.Select(v => v.Record.Id).ToArray();
        var metadata = await db.MedicalAttachments.AsNoTracking()
            .Where(a => ids.Contains(a.EncounterId))
            .OrderBy(a => a.UploadedAt)
            .Select(a => new { a.Id, a.EncounterId, a.MetadataCiphertext })
            .ToListAsync(ct);
        var attachments = metadata.ToLookup(a => a.EncounterId, a =>
            new AttachmentView(a.Id, Read<AttachmentMetadata>(ClinicalFields.AttachmentMetadata,
                a.Id, a.MetadataCiphertext).FileName));

        return visits.Select(v => new EncounterView(v.Record.Id, v.Appointment, v.Record.RecordedAt,
            Read<EncounterNote>(ClinicalFields.EncounterNote, v.Record.Id, v.Record.NoteCiphertext),
            attachments[v.Record.Id].ToArray())).ToArray();
    }

    public async Task<IReadOnlyList<LabView>> LabsAsync(IQueryable<Encounter> encounters, int limit, CancellationToken ct)
    {
        var rows = await db.LabReports.AsNoTracking().Where(r => encounters.Any(v => v.Id == r.EncounterId))
            .OrderByDescending(r => r.ReportedAt).Take(limit).ToListAsync(ct);
        return rows.Select(r => new LabView(r.Id, r.ReportedAt,
            Read<LabReportDetails>(ClinicalFields.LabReportDetails, r.Id, r.DetailsCiphertext))).ToArray();
    }

    public async Task<IReadOnlyList<PrescriptionView>> PrescriptionsAsync(
        IQueryable<Encounter> encounters, bool onlyActive, int limit, CancellationToken ct)
    {
        var query = db.Prescriptions.AsNoTracking().Where(p => encounters.Any(v => v.Id == p.EncounterId));
        var now = Now;
        if (onlyActive)
            query = query.Where(p => p.IssuedAt <= now && p.StartsAt <= now &&
                (p.EndsAt == null || p.EndsAt > now) && (p.RevokedAt == null || p.RevokedAt > now));

        var rows = await query.OrderByDescending(p => p.IssuedAt).Take(limit).ToListAsync(ct);
        return rows.Select(p => new PrescriptionView(p.Id, p.IssuedAt, p.StartsAt, p.EndsAt,
            p.RevokedAt, p.IsActiveAt(now),
            Read<PrescriptionDirections>(ClinicalFields.PrescriptionDirections, p.Id, p.DirectionsCiphertext))).ToArray();
    }

    public async Task<ScheduleSlot?> LockSlotAsync(Guid id, CancellationToken ct) =>
        (await db.ScheduleSlots.FromSqlInterpolated($"""
            SELECT * FROM "ScheduleSlots" WHERE "Id" = {id} FOR UPDATE
            """).ToListAsync(ct)).SingleOrDefault();

    public static async Task ValidateAsync<T>(IValidator<T> validator, T model, CancellationToken ct)
    {
        var result = await validator.ValidateAsync(model, ct);
        if (!result.IsValid)
            throw new PortalIssue(result.Errors[0].ErrorMessage);
    }
}

internal sealed class VisitOwner
{
    public required Appointment Appointment { get; init; }
    public required ScheduleSlot Slot { get; init; }
    public required string DoctorName { get; init; }
    public required string SpecialtyName { get; init; }
}
