namespace MedPortal.Domain;

public sealed class Conversation
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public required Guid PatientId { get; init; }
    public required Guid DoctorId { get; init; }
    public required DateTimeOffset CreatedAt { get; init; }
}

public enum MessageAuthor
{
    Patient = 1,
    Doctor
}

public sealed class Message
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public required Guid ConversationId { get; init; }
    public required MessageAuthor Author { get; init; }
    public required DateTimeOffset SentAt { get; init; }
    public DateTimeOffset? ReadAt { get; set; }
    public required byte[] BodyCiphertext { get; init; }
}
