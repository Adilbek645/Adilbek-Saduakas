namespace MedPortal.Domain;

public enum AuditAction
{
    Read = 1,
    Create,
    Update,
    Download,
    ChangeAccess
}

public enum AuditResource
{
    PatientRecord = 1,
    Appointment,
    Encounter,
    Attachment,
    LabReport,
    Prescription,
    Conversation,
    Account,
    Schedule,
    AuditLog
}

public enum AuditOutcome
{
    Allowed = 1,
    Denied
}

public sealed class AuditEvent
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public required Guid ActorId { get; init; }
    public Guid? PatientId { get; init; }
    public Guid? ResourceId { get; init; }
    public required AuditAction Action { get; init; }
    public required AuditResource Resource { get; init; }
    public required AuditOutcome Outcome { get; init; }
    public required DateTimeOffset OccurredAt { get; init; }
}
