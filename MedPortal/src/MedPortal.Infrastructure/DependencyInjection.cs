using MedPortal.Application.Privacy;
using MedPortal.Application.Portal;
using MedPortal.Infrastructure.Persistence;
using MedPortal.Infrastructure.Portal;
using MedPortal.Infrastructure.Privacy;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;

namespace MedPortal.Infrastructure;

public static class DependencyInjection
{
    public static IServiceCollection AddInfrastructure(this IServiceCollection services, string connectionString)
    {
        services.AddDbContext<PortalDbContext>(options => options.UseNpgsql(connectionString));
        services.AddDataProtection().SetApplicationName("MedPortal");
        services.AddSingleton<IClinicalDataProtector, ClinicalDataProtector>();
        services.AddSingleton(TimeProvider.System);
        services.AddScoped<PortalData>();
        services.AddScoped<AttachmentAccess>();
        services.AddScoped<IPatientPortal, PatientPortal>();
        services.AddScoped<IDoctorPortal, DoctorPortal>();
        services.AddScoped<IMessagingPortal, MessagingPortal>();
        services.AddScoped<IAdminPortal, AdminPortal>();
        services.AddScoped<DemoSeeder>();
        return services;
    }
}
