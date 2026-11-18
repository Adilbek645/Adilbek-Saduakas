namespace MedPortal.Domain;

public sealed class Patient
{
    public Guid Id { get; init; }
    public required byte[] ProfileCiphertext { get; set; }
}

public sealed record PatientProfile(string GivenName, string FamilyName, DateOnly? DateOfBirth);

public sealed class Specialty
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public required string Name { get; set; }
}

public sealed class Doctor
{
    public Guid Id { get; init; }
    public Guid SpecialtyId { get; set; }
    public required string DisplayName { get; set; }
    public bool IsBookable { get; set; } = true;
}
