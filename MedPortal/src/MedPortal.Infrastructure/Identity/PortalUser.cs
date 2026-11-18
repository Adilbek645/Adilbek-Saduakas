using Microsoft.AspNetCore.Identity;

namespace MedPortal.Infrastructure.Identity;

public sealed class PortalUser : IdentityUser<Guid>;

public static class PortalRoles
{
    public const string Patient = "Patient";
    public const string Doctor = "Doctor";
    public const string Admin = "Admin";
}
