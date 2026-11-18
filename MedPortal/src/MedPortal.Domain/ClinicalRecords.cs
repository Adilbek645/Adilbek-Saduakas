namespace MedPortal.Domain;

public sealed class Encounter
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public required Guid AppointmentId { get; init; }
    public required DateTimeOffset RecordedAt { get; init; }
    public required byte[] NoteCiphertext { get; set; }
}

public sealed record Diagnosis(string? Code, string Description);

public sealed record EncounterNote(
    string Summary,
    IReadOnlyList<Diagnosis> Diagnoses,
    string CarePlan);

public sealed class MedicalAttachment
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public required Guid EncounterId { get; init; }
    public required DateTimeOffset UploadedAt { get; init; }
    public required byte[] MetadataCiphertext { get; init; }
    public required byte[] ContentCiphertext { get; init; }

    public const int MaxContentBytes = 10 * 1024 * 1024;
}

public sealed record AttachmentMetadata(string FileName, string ContentType);

public sealed class LabReport
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public required Guid EncounterId { get; init; }
    public required DateTimeOffset ReportedAt { get; init; }
    public required byte[] DetailsCiphertext { get; set; }
}

public sealed record LabReportDetails(string Name, IReadOnlyList<LabReading> Readings);

public enum ReferenceFlag
{
    NoReference,
    WithinRange,
    BelowRange,
    AboveRange
}

public sealed record LabReading(
    string Name,
    decimal Value,
    string Unit,
    decimal? ReferenceLow,
    decimal? ReferenceHigh)
{
    public ReferenceFlag GetFlag()
    {
        if (Value < ReferenceLow)
            return ReferenceFlag.BelowRange;

        if (Value > ReferenceHigh)
            return ReferenceFlag.AboveRange;

        return ReferenceLow is null && ReferenceHigh is null
            ? ReferenceFlag.NoReference
            : ReferenceFlag.WithinRange;
    }
}

public sealed class Prescription
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public required Guid EncounterId { get; init; }
    public required DateTimeOffset IssuedAt { get; init; }
    public required DateTimeOffset StartsAt { get; init; }
    public DateTimeOffset? EndsAt { get; init; }
    public DateTimeOffset? RevokedAt { get; set; }
    public required byte[] DirectionsCiphertext { get; init; }

    public bool IsActiveAt(DateTimeOffset instant) =>
        IssuedAt <= instant && StartsAt <= instant &&
        (EndsAt is null || instant < EndsAt) &&
        (RevokedAt is null || instant < RevokedAt);
}

public sealed record PrescriptionDirections(
    string Medication,
    string Dose,
    string Route,
    string Frequency,
    string? Instructions);
