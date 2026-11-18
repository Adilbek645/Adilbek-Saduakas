using FluentValidation;
using MedPortal.Application.Identity;
using MedPortal.Application.Portal;
using MedPortal.Application.Validation;
using MedPortal.Domain;
using MedPortal.Infrastructure;
using MedPortal.Infrastructure.Portal;
using MedPortal.Web.Auth;
using MedPortal.Web.Portal;
using Serilog;

var identityCommand = args.Length == 1 && args[0] is "--initialize-identity" or "--provision-staff" or "--seed-demo"
    ? args[0] : null;
var builder = WebApplication.CreateBuilder(identityCommand is null ? args : []);
builder.Host.UseSerilog((_, logger) => logger
    .MinimumLevel.Information()
    .MinimumLevel.Override("Microsoft", Serilog.Events.LogEventLevel.Warning)
    .WriteTo.Console());

var connectionString = builder.Configuration.GetConnectionString("Portal")
    ?? throw new InvalidOperationException("Configure ConnectionStrings:Portal before running the portal.");

builder.Services.AddInfrastructure(connectionString);
builder.Services.AddPortalIdentity();
builder.Services.AddScoped<IValidator<Registration>, RegistrationValidator>();
builder.Services.AddScoped<IValidator<ScheduleSlot>, ScheduleSlotValidator>();
builder.Services.AddScoped<IValidator<LabReportDetails>, LabReportDetailsValidator>();
builder.Services.AddScoped<IValidator<EncounterNote>, EncounterNoteValidator>();
builder.Services.AddScoped<IValidator<PrescriptionDirections>, PrescriptionDirectionsValidator>();
builder.Services.AddScoped<IValidator<string>, MessageValidator>();
builder.Services.AddSingleton(new PortalTime(builder.Configuration["Portal:TimeZone"] ?? "Asia/Qyzylorda"));
builder.Services.AddRazorPages(options =>
{
    options.Conventions.AuthorizeFolder("/Patient", PortalPolicies.Patient);
    options.Conventions.AuthorizeFolder("/Doctor", PortalPolicies.Doctor);
    options.Conventions.AuthorizeFolder("/Admin", PortalPolicies.Admin);
});

var app = builder.Build();
if (identityCommand is not null)
{
    if (identityCommand == "--seed-demo")
    {
        if (!app.Environment.IsDevelopment())
        {
            Console.Error.WriteLine("Демонстрационные записи доступны только в среде Development.");
            Environment.ExitCode = 1;
            return;
        }

        if (await IdentityCommands.RunAsync(app.Services, false) != 0)
        {
            Environment.ExitCode = 1;
            return;
        }
        await using var scope = app.Services.CreateAsyncScope();
        var password = await scope.ServiceProvider.GetRequiredService<DemoSeeder>().SeedAsync(CancellationToken.None);
        if (password is null)
        {
            Console.Error.WriteLine("Для демонстрации нужна база без учётных записей.");
            Environment.ExitCode = 1;
            return;
        }
        Console.WriteLine("Аккаунты: patient@medportal.test, doctor@medportal.test, admin@medportal.test");
        Console.WriteLine($"Общий временный пароль демонстрации: {password}");
        return;
    }

    Environment.ExitCode = await IdentityCommands.RunAsync(app.Services, identityCommand == "--provision-staff");
    return;
}

AccountMail.ValidateConfiguration(app.Configuration, app.Environment);
if (!app.Environment.IsDevelopment())
    app.UseHsts();

app.UseHttpsRedirection();
app.Use(async (context, next) =>
{
    context.Response.Headers["Referrer-Policy"] = "no-referrer";
    context.Response.Headers["X-Content-Type-Options"] = "nosniff";
    context.Response.Headers["Content-Security-Policy"] = "default-src 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'self'; base-uri 'self'";
    await next();
});
app.UseStaticFiles();
app.UseRouting();
app.UseRateLimiter();
app.UseAuthentication();
app.UseAuthorization();
app.MapRazorPages();

app.Run();
