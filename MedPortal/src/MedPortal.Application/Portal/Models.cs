using MedPortal.Domain;

namespace MedPortal.Application.Portal;

public sealed record Choice(Guid Id, string Name);
public sealed record SlotView(Guid Id, Guid DoctorId, string Doctor, string Specialty,
    DateTimeOffset Start, DateTimeOffset End, bool IsOpen, bool IsOccupied);
public sealed record AppointmentView(Guid Id, string Person, string Specialty, DateTimeOffset Start,
    DateTimeOffset End, AppointmentStatus Status);
public sealed record AttachmentView(Guid Id, string Name);
public sealed record AttachmentDownload(string Name, string ContentType, byte[] Content);
public sealed record EncounterView(Guid Id, AppointmentView Appointment, DateTimeOffset RecordedAt,
    EncounterNote Note, IReadOnlyList<AttachmentView> Attachments);
public sealed record LabView(Guid Id, DateTimeOffset ReportedAt, LabReportDetails Report);
public sealed record PrescriptionView(Guid Id, DateTimeOffset IssuedAt, DateTimeOffset StartsAt,
    DateTimeOffset? EndsAt, DateTimeOffset? RevokedAt, bool Active, PrescriptionDirections Directions);
public sealed record PatientHome(IReadOnlyList<AppointmentView> Upcoming, IReadOnlyList<LabView> Labs,
    IReadOnlyList<PrescriptionView> Prescriptions);
public sealed record VisitView(AppointmentView Appointment, EncounterView? Encounter,
    IReadOnlyList<LabView> Labs, IReadOnlyList<PrescriptionView> Prescriptions);
public sealed record PatientSummary(string Name, DateTimeOffset LastAppointment, Guid LastAppointmentId, int VisitCount);
public sealed record ThreadView(Guid Id, string Person, bool Unread, DateTimeOffset? LastMessageAt);
public sealed record MessageView(bool Mine, string Body, DateTimeOffset SentAt);
public sealed record Inbox(IReadOnlyList<ThreadView> Threads, IReadOnlyList<Choice> Contacts,
    ThreadView? Active, IReadOnlyList<MessageView> Messages);
public sealed record UserView(Guid Id, string Email, string Role, bool EmailConfirmed, bool TwoFactor, bool Suspended);
public sealed record DoctorView(Guid Id, string Name, string Specialty, bool IsBookable);
public sealed record AuditView(DateTimeOffset At, string Actor, AuditAction Action, AuditResource Resource,
    AuditOutcome Outcome, Guid? PatientId, Guid? ResourceId);
public sealed record AdminHome(int Accounts, int Doctors, int UpcomingSlots, int AuditEvents);

public sealed class PortalIssue(string message, bool hidden = false) : Exception(message)
{
    public bool Hidden { get; } = hidden;
    public static PortalIssue Missing() => new("Запись недоступна.", hidden: true);
}
