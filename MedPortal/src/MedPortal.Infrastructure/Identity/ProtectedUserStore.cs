using MedPortal.Infrastructure.Persistence;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Identity.EntityFrameworkCore;

namespace MedPortal.Infrastructure.Identity;

public sealed class ProtectedUserStore(
    PortalDbContext db, IDataProtectionProvider dataProtection, IdentityErrorDescriber errors)
    : UserStore<PortalUser, IdentityRole<Guid>, PortalDbContext, Guid>(db, errors)
{
    public override Task SetTokenAsync(PortalUser user, string loginProvider, string name, string? value,
        CancellationToken cancellationToken) =>
        base.SetTokenAsync(user, loginProvider, name,
            value is null ? null : ForToken(user, loginProvider, name).Protect(value), cancellationToken);

    public override async Task<string?> GetTokenAsync(PortalUser user, string loginProvider, string name,
        CancellationToken cancellationToken)
    {
        var ciphertext = await base.GetTokenAsync(user, loginProvider, name, cancellationToken);
        return ciphertext is null ? null : ForToken(user, loginProvider, name).Unprotect(ciphertext);
    }

    private IDataProtector ForToken(PortalUser user, string provider, string name) =>
        dataProtection.CreateProtector("MedPortal.IdentityToken.v1", user.Id.ToString("N"), provider, name);
}
