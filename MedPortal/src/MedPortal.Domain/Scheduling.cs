namespace MedPortal.Domain;

public enum AppointmentStatus
{
    Booked = 1,
    Cancelled,
    Completed,
    NoShow
}

public sealed class ScheduleSlot
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public required Guid DoctorId { get; init; }
    public required DateTimeOffset StartsAt { get; init; }
    public required DateTimeOffset EndsAt { get; init; }
    public bool IsOpen { get; set; } = true;
}

public sealed class Appointment
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public required Guid SlotId { get; init; }
    public required Guid PatientId { get; init; }
    public required DateTimeOffset BookedAt { get; init; }
    public AppointmentStatus Status { get; set; } = AppointmentStatus.Booked;
}
