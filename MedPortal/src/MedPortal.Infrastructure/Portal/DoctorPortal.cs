using FluentValidation;
using MedPortal.Application.Portal;
using MedPortal.Application.Privacy;
using MedPortal.Domain;
using MedPortal.Infrastructure.Persistence;
using Microsoft.EntityFrameworkCore;

namespace MedPortal.Infrastructure.Portal;

internal sealed class DoctorPortal(PortalDbContext db, PortalData data, AttachmentAccess attachments,
    IValidator<EncounterNote> notes, IValidator<LabReportDetails> reports,
    IValidator<PrescriptionDirections> prescriptions) : IDoctorPortal
{
    public async Task<IReadOnlyList<SlotView>> ScheduleAsync(Guid doctor, CancellationToken ct)
    {
        var since = data.Now.AddDays(-7);
        return await (from slot in db.ScheduleSlots.AsNoTracking()
                      join profile in db.Doctors.AsNoTracking() on slot.DoctorId equals profile.Id
                      join field in db.Specialties.AsNoTracking() on profile.SpecialtyId equals field.Id
                      where slot.DoctorId == doctor && slot.EndsAt >= since
                      orderby slot.StartsAt
                      select new SlotView(slot.Id, doctor, profile.DisplayName, field.Name, slot.StartsAt, slot.EndsAt,
                          slot.IsOpen, db.Appointments.Any(a => a.SlotId == slot.Id &&
                              a.Status != AppointmentStatus.Cancelled))).ToListAsync(ct);
    }

    public async Task<IReadOnlyList<AppointmentView>> AppointmentsAsync(Guid doctor, bool upcomingOnly, CancellationToken ct)
    {
        var now = data.Now;
        var query = data.Owners.Where(x => x.Slot.DoctorId == doctor && x.Appointment.Status != AppointmentStatus.Cancelled);
        if (upcomingOnly)
            query = query.Where(x => x.Slot.EndsAt > now && x.Appointment.Status == AppointmentStatus.Booked);

        var rows = await (upcomingOnly ? query.OrderBy(x => x.Slot.StartsAt).Take(5)
            : query.OrderByDescending(x => x.Slot.StartsAt)).ToListAsync(ct);
        var names = await data.PatientNamesAsync(rows.Select(x => x.Appointment.PatientId), ct);
        foreach (var row in rows)
            data.Audit(doctor, AuditAction.Read, AuditResource.Appointment, row.Appointment.Id, row.Appointment.PatientId);
        await db.SaveChangesAsync(ct);
        return rows.Select(x => data.Appointment(x, names[x.Appointment.PatientId])).ToArray();
    }

    public async Task<IReadOnlyList<PatientSummary>> PatientsAsync(Guid doctor, CancellationToken ct)
    {
        var rows = await data.Owners.Where(x => x.Slot.DoctorId == doctor &&
                x.Appointment.Status != AppointmentStatus.Cancelled)
            .OrderByDescending(x => x.Slot.StartsAt)
            .Select(x => new { x.Appointment.PatientId, x.Appointment.Id, x.Slot.StartsAt })
            .ToListAsync(ct);
        var names = await data.PatientNamesAsync(rows.Select(x => x.PatientId), ct);
        foreach (var patient in names.Keys)
            data.Audit(doctor, AuditAction.Read, AuditResource.PatientRecord, patient, patient);
        await db.SaveChangesAsync(ct);
        return rows.GroupBy(x => x.PatientId)
            .Select(g => new PatientSummary(names[g.Key], g.First().StartsAt, g.First().Id, g.Count())).ToArray();
    }

    public async Task<VisitView> VisitAsync(Guid doctor, Guid appointment, CancellationToken ct)
    {
        var owner = await OwnedVisitAsync(doctor, appointment, AuditAction.Read, AuditResource.Encounter, ct);
        var patient = owner.Appointment.PatientId;
        var profile = await data.PatientNamesAsync([patient], ct);
        var display = data.Appointment(owner, profile[patient]);
        var scope = db.Encounters.AsNoTracking().Where(e => e.AppointmentId == appointment);
        var encounter = await scope.SingleOrDefaultAsync(ct);
        var result = encounter is null ? null : (await data.EncounterViewsAsync([(encounter, display)], ct))[0];
        var labRows = await data.LabsAsync(scope, int.MaxValue, ct);
        var rxRows = await data.PrescriptionsAsync(scope, false, int.MaxValue, ct);
        data.Audit(doctor, AuditAction.Read, AuditResource.Encounter, encounter?.Id ?? appointment, patient);
        if (encounter is not null)
        {
            data.Audit(doctor, AuditAction.Read, AuditResource.LabReport, null, patient);
            data.Audit(doctor, AuditAction.Read, AuditResource.Prescription, null, patient);
        }
        await db.SaveChangesAsync(ct);
        return new VisitView(display, result, labRows, rxRows);
    }

    public async Task SaveNoteAsync(Guid doctor, Guid appointment, EncounterNote note, CancellationToken ct)
    {
        var owner = await OwnedVisitAsync(doctor, appointment, AuditAction.Update, AuditResource.Encounter, ct);
        await PortalData.ValidateAsync(notes, note, ct);
        if (owner.Slot.StartsAt > data.Now)
            throw new PortalIssue("Заключение доступно с начала приёма.");

        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        var encounter = await db.Encounters.SingleOrDefaultAsync(e => e.AppointmentId == appointment, ct);
        var action = AuditAction.Update;
        if (encounter is null)
        {
            var changed = await db.Appointments.Where(a => a.Id == appointment && a.Status == AppointmentStatus.Booked)
                .ExecuteUpdateAsync(update => update.SetProperty(a => a.Status, AppointmentStatus.Completed), ct);
            if (changed == 0)
                throw new PortalIssue("Статус записи изменился. Обновите страницу.");

            var id = Guid.NewGuid();
            encounter = new Encounter
            {
                Id = id, AppointmentId = appointment, RecordedAt = data.Now,
                NoteCiphertext = data.Write(ClinicalFields.EncounterNote, id, note)
            };
            db.Encounters.Add(encounter);
            action = AuditAction.Create;
        }
        else
        {
            encounter.NoteCiphertext = data.Write(ClinicalFields.EncounterNote, encounter.Id, note);
        }

        data.Audit(doctor, action, AuditResource.Encounter, encounter.Id, owner.Appointment.PatientId);
        await db.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);
    }

    public async Task AddLabAsync(Guid doctor, Guid appointment, LabReportDetails report, CancellationToken ct)
    {
        var (visit, patient) = await RequireEncounterAsync(doctor, appointment, AuditAction.Create, AuditResource.LabReport, ct);
        await PortalData.ValidateAsync(reports, report, ct);
        var id = Guid.NewGuid();
        db.LabReports.Add(new LabReport
        {
            Id = id, EncounterId = visit, ReportedAt = data.Now,
            DetailsCiphertext = data.Write(ClinicalFields.LabReportDetails, id, report)
        });
        data.Audit(doctor, AuditAction.Create, AuditResource.LabReport, id, patient);
        await db.SaveChangesAsync(ct);
    }

    public async Task AddPrescriptionAsync(Guid doctor, Guid appointment, PrescriptionDirections directions,
        DateTimeOffset startsAt, DateTimeOffset? endsAt, CancellationToken ct)
    {
        var (visit, patient) = await RequireEncounterAsync(doctor, appointment, AuditAction.Create, AuditResource.Prescription, ct);
        await PortalData.ValidateAsync(prescriptions, directions, ct);
        if (endsAt <= startsAt)
            throw new PortalIssue("Окончание действия должно быть позже начала.");

        var id = Guid.NewGuid();
        db.Prescriptions.Add(new Prescription
        {
            Id = id, EncounterId = visit, IssuedAt = data.Now, StartsAt = startsAt, EndsAt = endsAt,
            DirectionsCiphertext = data.Write(ClinicalFields.PrescriptionDirections, id, directions)
        });
        data.Audit(doctor, AuditAction.Create, AuditResource.Prescription, id, patient);
        await db.SaveChangesAsync(ct);
    }

    public async Task RevokePrescriptionAsync(Guid doctor, Guid appointment, Guid prescription, CancellationToken ct)
    {
        var (visit, patient) = await RequireEncounterAsync(doctor, appointment, AuditAction.Update, AuditResource.Prescription, ct);
        var row = await db.Prescriptions.SingleOrDefaultAsync(p => p.Id == prescription && p.EncounterId == visit, ct);
        if (row is null)
            throw await data.DenyAsync(doctor, AuditAction.Update, AuditResource.Prescription, prescription, ct);
        if (row.RevokedAt is not null)
            return;

        row.RevokedAt = data.Now;
        data.Audit(doctor, AuditAction.Update, AuditResource.Prescription, prescription, patient);
        await db.SaveChangesAsync(ct);
    }

    public async Task AddAttachmentAsync(Guid doctor, Guid appointment, AttachmentDownload attachment, CancellationToken ct)
    {
        var (visit, patient) = await RequireEncounterAsync(doctor, appointment, AuditAction.Create, AuditResource.Attachment, ct);
        var id = Guid.NewGuid();
        db.MedicalAttachments.Add(new MedicalAttachment
        {
            Id = id, EncounterId = visit, UploadedAt = data.Now,
            MetadataCiphertext = data.Write(ClinicalFields.AttachmentMetadata, id,
                new AttachmentMetadata(attachment.Name, attachment.ContentType)),
            ContentCiphertext = data.ProtectAttachment(id, attachment.Content)
        });
        data.Audit(doctor, AuditAction.Create, AuditResource.Attachment, id, patient);
        await db.SaveChangesAsync(ct);
    }

    public Task<AttachmentDownload> DownloadAsync(Guid doctor, Guid attachment, CancellationToken ct) =>
        attachments.DownloadAsync(doctor, true, attachment, ct);

    private async Task<VisitOwner> OwnedVisitAsync(Guid doctor, Guid id, AuditAction action, AuditResource resource,
        CancellationToken ct)
    {
        var owner = await data.Owners.SingleOrDefaultAsync(x => x.Appointment.Id == id &&
            x.Slot.DoctorId == doctor && x.Appointment.Status != AppointmentStatus.Cancelled, ct);
        return owner ?? throw await data.DenyAsync(doctor, action, resource, id, ct);
    }

    private async Task<(Guid Encounter, Guid Patient)> RequireEncounterAsync(
        Guid doctor, Guid appointment, AuditAction action, AuditResource resource, CancellationToken ct)
    {
        var owner = await OwnedVisitAsync(doctor, appointment, action, resource, ct);
        var encounter = await db.Encounters.AsNoTracking().SingleOrDefaultAsync(e => e.AppointmentId == appointment, ct)
            ?? throw new PortalIssue("Сначала сохраните заключение по этому приёму.");
        return (encounter.Id, owner.Appointment.PatientId);
    }
}
