using MedPortal.Infrastructure.Persistence;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Design;

namespace MedPortal.Web;

public sealed class PortalDbContextFactory : IDesignTimeDbContextFactory<PortalDbContext>
{
    public PortalDbContext CreateDbContext(string[] args)
    {
        var configuration = new ConfigurationBuilder()
            .AddUserSecrets<PortalDbContextFactory>(optional: true)
            .AddEnvironmentVariables()
            .Build();

        // EF can compare models and generate SQL without connecting to a database.
        var connectionString = configuration.GetConnectionString("Portal")
            ?? "Host=127.0.0.1;Port=1;Database=medportal_design_time;Username=design_time";

        return new PortalDbContext(new DbContextOptionsBuilder<PortalDbContext>()
            .UseNpgsql(connectionString)
            .Options);
    }
}
