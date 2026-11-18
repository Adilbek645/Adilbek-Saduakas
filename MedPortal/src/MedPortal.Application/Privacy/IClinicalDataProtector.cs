namespace MedPortal.Application.Privacy;

public interface IClinicalDataProtector
{
    byte[] Protect(string field, Guid recordId, ReadOnlySpan<byte> plaintext);
    byte[] Unprotect(string field, Guid recordId, ReadOnlySpan<byte> ciphertext);
}

public static class ClinicalFields
{
    public const string PatientProfile = "patient-profile";
    public const string EncounterNote = "encounter-note";
    public const string AttachmentMetadata = "attachment-metadata";
    public const string AttachmentContent = "attachment-content";
    public const string LabReportDetails = "lab-report-details";
    public const string PrescriptionDirections = "prescription-directions";
    public const string MessageBody = "message-body";
}
