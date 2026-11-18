using System.Security.Cryptography;
using MedPortal.Application.Privacy;
using MedPortal.Domain;
using MedPortal.Infrastructure.Identity;
using MedPortal.Infrastructure.Persistence;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;

namespace MedPortal.Infrastructure.Portal;

public sealed class DemoSeeder(PortalDbContext db, AccountProvisioner provisioner, UserManager<PortalUser> users,
    IClinicalDataProtector protector, TimeProvider clock)
{
    private readonly PortalData data = new(db, protector, clock);

    public async Task<string?> SeedAsync(CancellationToken ct)
    {
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        if (await db.Users.AnyAsync(ct))
            return null;

        var password = Convert.ToHexString(RandomNumberGenerator.GetBytes(18));
        const string patientEmail = "patient@medportal.test";
        const string doctorEmail = "doctor@medportal.test";
        const string adminEmail = "admin@medportal.test";
        RequireSuccess(await provisioner.RegisterPatientAsync(new()
        {
            Email = patientEmail, GivenName = "Айдана", FamilyName = "Нурова", Password = password
        }, ct));
        RequireSuccess(await provisioner.InviteStaffAsync(doctorEmail, PortalRoles.Doctor,
            "Алина Серикова", "Терапия", ct));
        RequireSuccess(await provisioner.InviteStaffAsync(adminEmail, PortalRoles.Admin, null, null, ct));

        await ConfirmAsync(patientEmail);
        var doctor = await ConfirmAsync(doctorEmail, password);
        await ConfirmAsync(adminEmail, password);
        var patient = (await users.FindByEmailAsync(patientEmail))!.Id;
        var profile = await db.Doctors.SingleAsync(d => d.Id == doctor.Id, ct);
        profile.IsBookable = true;

        var now = data.Now;
        var clinicZone = TimeZoneInfo.FindSystemTimeZoneById("Asia/Qyzylorda");
        var localDate = TimeZoneInfo.ConvertTime(now, clinicZone).Date;
        ScheduleSlot Slot(int day, int hour)
        {
            var start = TimeZoneInfo.ConvertTimeToUtc(localDate.AddDays(day).AddHours(hour), clinicZone);
            return new ScheduleSlot
            {
                DoctorId = doctor.Id, StartsAt = start, EndsAt = start.AddMinutes(30)
            };
        }
        var past = Slot(-4, 9);
        var anotherPast = Slot(-1, 15);
        var next = Slot(2, 10);
        db.ScheduleSlots.AddRange(past, anotherPast, next, Slot(2, 11), Slot(4, 14), Slot(6, 10));
        var completed = new Appointment
        {
            SlotId = past.Id, PatientId = patient, BookedAt = now.AddDays(-6), Status = AppointmentStatus.Completed
        };
        db.Appointments.AddRange(completed,
            new Appointment { SlotId = anotherPast.Id, PatientId = patient, BookedAt = now.AddDays(-3) },
            new Appointment { SlotId = next.Id, PatientId = patient, BookedAt = now.AddDays(-1) });
        var visitId = Guid.NewGuid();
        var labId = Guid.NewGuid();
        var rxId = Guid.NewGuid();
        var messageId = Guid.NewGuid();
        var note = new EncounterNote(
            "Демонстрационное заключение по контрольному визиту. Все данные в записи вымышлены.",
            [new Diagnosis(null, "Контрольный осмотр")],
            "Результаты анализа доступны в кабинете. Вопросы по работе портала можно проверить в переписке.");
        var report = new LabReportDetails("Общий анализ крови (демо)",
            [new LabReading("Гемоглобин", 129, "г/л", 120, 150),
             new LabReading("Лейкоциты", 10.8m, "×10⁹/л", 4, 9),
             new LabReading("Тромбоциты", 242, "×10⁹/л", 150, 400)]);
        var directions = new PrescriptionDirections("Учебный образец рецепта", "Демо", "Демо", "Демо",
            "Вымышленная запись для проверки интерфейса.");
        var thread = new Conversation { PatientId = patient, DoctorId = doctor.Id, CreatedAt = now.AddDays(-2) };

        db.Encounters.Add(new Encounter
        {
            Id = visitId, AppointmentId = completed.Id, RecordedAt = now.AddDays(-4),
            NoteCiphertext = data.Write(ClinicalFields.EncounterNote, visitId, note)
        });
        db.LabReports.Add(new LabReport
        {
            Id = labId, EncounterId = visitId, ReportedAt = now.AddDays(-2),
            DetailsCiphertext = data.Write(ClinicalFields.LabReportDetails, labId, report)
        });
        db.Prescriptions.Add(new Prescription
        {
            Id = rxId, EncounterId = visitId, IssuedAt = now.AddDays(-3), StartsAt = now.AddDays(-3),
            EndsAt = now.AddDays(7), DirectionsCiphertext = data.Write(ClinicalFields.PrescriptionDirections, rxId, directions)
        });
        db.Conversations.Add(thread);
        db.Messages.Add(new Message
        {
            Id = messageId, ConversationId = thread.Id, Author = MessageAuthor.Doctor, SentAt = now.AddDays(-2),
            BodyCiphertext = data.Write(ClinicalFields.MessageBody, messageId,
                "Здравствуйте! Результаты учебного анализа доступны во вкладке «Анализы».")
        });
        await db.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);
        return password;
    }

    private async Task<PortalUser> ConfirmAsync(string email, string? password = null)
    {
        var user = (await users.FindByEmailAsync(email))!;
        RequireSuccess(await users.ConfirmEmailAsync(user, await users.GenerateEmailConfirmationTokenAsync(user)));
        if (password is not null)
            RequireSuccess(await users.AddPasswordAsync(user, password));
        return user;
    }

    private static void RequireSuccess(IdentityResult result)
    {
        if (!result.Succeeded)
            throw new InvalidOperationException("Could not initialize demo accounts.");
    }
}
