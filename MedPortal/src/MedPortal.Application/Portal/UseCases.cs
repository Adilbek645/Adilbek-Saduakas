using MedPortal.Domain;

namespace MedPortal.Application.Portal;

public interface IPatientPortal
{
    Task<PatientHome> HomeAsync(Guid patient, CancellationToken ct);
    Task<IReadOnlyList<Choice>> SpecialtiesAsync(CancellationToken ct);
    Task<IReadOnlyList<Choice>> DoctorsAsync(Guid? specialty, CancellationToken ct);
    Task<IReadOnlyList<SlotView>> AvailableAsync(Guid? specialty, Guid? doctor, CancellationToken ct);
    Task BookAsync(Guid patient, Guid slot, CancellationToken ct);
    Task CancelAsync(Guid patient, Guid appointment, CancellationToken ct);
    Task<IReadOnlyList<AppointmentView>> AppointmentsAsync(Guid patient, CancellationToken ct);
    Task<IReadOnlyList<EncounterView>> RecordAsync(Guid patient, CancellationToken ct);
    Task<IReadOnlyList<LabView>> LabsAsync(Guid patient, CancellationToken ct);
    Task<IReadOnlyList<PrescriptionView>> PrescriptionsAsync(Guid patient, CancellationToken ct);
    Task<AttachmentDownload> DownloadAsync(Guid patient, Guid attachment, CancellationToken ct);
}

public interface IDoctorPortal
{
    Task<IReadOnlyList<SlotView>> ScheduleAsync(Guid doctor, CancellationToken ct);
    Task<IReadOnlyList<AppointmentView>> AppointmentsAsync(Guid doctor, bool upcomingOnly, CancellationToken ct);
    Task<IReadOnlyList<PatientSummary>> PatientsAsync(Guid doctor, CancellationToken ct);
    Task<VisitView> VisitAsync(Guid doctor, Guid appointment, CancellationToken ct);
    Task SaveNoteAsync(Guid doctor, Guid appointment, EncounterNote note, CancellationToken ct);
    Task AddLabAsync(Guid doctor, Guid appointment, LabReportDetails report, CancellationToken ct);
    Task AddPrescriptionAsync(Guid doctor, Guid appointment, PrescriptionDirections directions,
        DateTimeOffset startsAt, DateTimeOffset? endsAt, CancellationToken ct);
    Task RevokePrescriptionAsync(Guid doctor, Guid appointment, Guid prescription, CancellationToken ct);
    Task AddAttachmentAsync(Guid doctor, Guid appointment, AttachmentDownload attachment, CancellationToken ct);
    Task<AttachmentDownload> DownloadAsync(Guid doctor, Guid attachment, CancellationToken ct);
}

public interface IMessagingPortal
{
    Task<Inbox> ReadAsync(Guid actor, bool isDoctor, Guid? thread, CancellationToken ct);
    Task<Guid> StartAsync(Guid actor, bool isDoctor, Guid contact, CancellationToken ct);
    Task SendAsync(Guid actor, bool isDoctor, Guid thread, string body, CancellationToken ct);
}

public interface IAdminPortal
{
    Task<AdminHome> HomeAsync(CancellationToken ct);
    Task<IReadOnlyList<UserView>> UsersAsync(string? search, CancellationToken ct);
    Task SetSuspendedAsync(Guid admin, Guid user, bool suspended, CancellationToken ct);
    Task<IReadOnlyList<DoctorView>> DoctorsAsync(CancellationToken ct);
    Task AddDoctorAsync(Guid admin, string email, string name, string specialty, CancellationToken ct);
    Task SetBookableAsync(Guid admin, Guid doctor, bool bookable, CancellationToken ct);
    Task<IReadOnlyList<SlotView>> ScheduleAsync(Guid? doctor, CancellationToken ct);
    Task AddSlotAsync(Guid admin, Guid doctor, DateTimeOffset start, DateTimeOffset end, CancellationToken ct);
    Task SetOpenAsync(Guid admin, Guid slot, bool open, CancellationToken ct);
    Task<IReadOnlyList<AuditView>> AuditAsync(Guid admin, AuditResource? resource, AuditOutcome? outcome, CancellationToken ct);
}
