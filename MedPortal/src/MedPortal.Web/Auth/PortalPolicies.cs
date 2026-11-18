using MedPortal.Infrastructure.Identity;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Identity;

namespace MedPortal.Web.Auth;

public static class PortalPolicies
{
    public const string Patient = "PatientArea";
    public const string Doctor = "DoctorArea";
    public const string Admin = "AdminArea";
    public const string Messages = "MessagesArea";
    public const string SignOut = "SignedIn";

    public static IServiceCollection AddPortalAuthorization(this IServiceCollection services)
    {
        var active = new ActiveAccountRequirement();
        var standard = new AuthorizationPolicyBuilder().RequireAuthenticatedUser().AddRequirements(active).Build();
        services.AddScoped<IAuthorizationHandler, ActiveAccountHandler>();
        services.AddAuthorizationBuilder()
            .SetDefaultPolicy(standard)
            .SetFallbackPolicy(standard)
            .AddPolicy(SignOut, policy => policy.RequireAuthenticatedUser())
            .AddPolicy(Patient, policy => policy.RequireAuthenticatedUser().RequireRole(PortalRoles.Patient)
                .AddRequirements(active))
            .AddPolicy(Doctor, policy => policy.RequireAuthenticatedUser().RequireRole(PortalRoles.Doctor)
                .RequireClaim("amr", "mfa").AddRequirements(active))
            .AddPolicy(Admin, policy => policy.RequireAuthenticatedUser().RequireRole(PortalRoles.Admin)
                .RequireClaim("amr", "mfa").AddRequirements(active))
            .AddPolicy(Messages, policy => policy.RequireAuthenticatedUser().AddRequirements(active)
                .RequireAssertion(context => context.User.IsInRole(PortalRoles.Patient) ||
                    context.User.IsInRole(PortalRoles.Doctor) && context.User.HasClaim("amr", "mfa")));
        return services;
    }
}

internal sealed class ActiveAccountRequirement : IAuthorizationRequirement;

internal sealed class ActiveAccountHandler(UserManager<PortalUser> users)
    : AuthorizationHandler<ActiveAccountRequirement>
{
    protected override async Task HandleRequirementAsync(AuthorizationHandlerContext context, ActiveAccountRequirement requirement)
    {
        if (context.User.Identity?.IsAuthenticated == true &&
            await users.GetUserAsync(context.User) is { } user && !await users.IsLockedOutAsync(user))
            context.Succeed(requirement);
    }
}
