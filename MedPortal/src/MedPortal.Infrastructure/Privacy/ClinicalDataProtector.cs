using MedPortal.Application.Privacy;
using Microsoft.AspNetCore.DataProtection;

namespace MedPortal.Infrastructure.Privacy;

internal sealed class ClinicalDataProtector(IDataProtectionProvider provider) : IClinicalDataProtector
{
    public byte[] Protect(string field, Guid recordId, ReadOnlySpan<byte> plaintext) =>
        ForField(field, recordId).Protect(plaintext.ToArray());

    public byte[] Unprotect(string field, Guid recordId, ReadOnlySpan<byte> ciphertext) =>
        ForField(field, recordId).Unprotect(ciphertext.ToArray());

    private IDataProtector ForField(string field, Guid recordId) =>
        provider.CreateProtector("MedPortal.ClinicalData.v1", field, recordId.ToString("N"));
}
