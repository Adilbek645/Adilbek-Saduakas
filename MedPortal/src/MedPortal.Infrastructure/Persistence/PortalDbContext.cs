using MedPortal.Domain;
using MedPortal.Infrastructure.Identity;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Identity.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore;

namespace MedPortal.Infrastructure.Persistence;

public sealed class PortalDbContext(DbContextOptions<PortalDbContext> options)
    : IdentityDbContext<PortalUser, IdentityRole<Guid>, Guid>(options)
{
    public DbSet<Patient> Patients => Set<Patient>();
    public DbSet<Specialty> Specialties => Set<Specialty>();
    public DbSet<Doctor> Doctors => Set<Doctor>();
    public DbSet<ScheduleSlot> ScheduleSlots => Set<ScheduleSlot>();
    public DbSet<Appointment> Appointments => Set<Appointment>();
    public DbSet<Encounter> Encounters => Set<Encounter>();
    public DbSet<MedicalAttachment> MedicalAttachments => Set<MedicalAttachment>();
    public DbSet<LabReport> LabReports => Set<LabReport>();
    public DbSet<Prescription> Prescriptions => Set<Prescription>();
    public DbSet<Conversation> Conversations => Set<Conversation>();
    public DbSet<Message> Messages => Set<Message>();
    public DbSet<AuditEvent> AuditEvents => Set<AuditEvent>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        base.OnModelCreating(model);
        model.HasPostgresExtension("btree_gist");

        model.Entity<Patient>(entity =>
        {
            entity.Property(x => x.Id).ValueGeneratedNever();
            entity.HasOne<PortalUser>().WithOne()
                .HasForeignKey<Patient>(x => x.Id).OnDelete(DeleteBehavior.Restrict);
        });

        model.Entity<Specialty>(entity =>
        {
            entity.Property(x => x.Name).HasMaxLength(120);
            entity.HasIndex(x => x.Name).IsUnique();
        });

        model.Entity<Doctor>(entity =>
        {
            entity.Property(x => x.Id).ValueGeneratedNever();
            entity.Property(x => x.DisplayName).HasMaxLength(160);
            entity.HasOne<PortalUser>().WithOne()
                .HasForeignKey<Doctor>(x => x.Id).OnDelete(DeleteBehavior.Restrict);
            entity.HasOne<Specialty>().WithMany()
                .HasForeignKey(x => x.SpecialtyId).OnDelete(DeleteBehavior.Restrict);
        });

        model.Entity<ScheduleSlot>(entity =>
        {
            entity.ToTable("ScheduleSlots", table =>
                table.HasCheckConstraint("CK_ScheduleSlots_Time", "\"EndsAt\" > \"StartsAt\""));
            entity.HasOne<Doctor>().WithMany()
                .HasForeignKey(x => x.DoctorId).OnDelete(DeleteBehavior.Restrict);
            entity.HasIndex(x => new { x.DoctorId, x.StartsAt });
        });

        model.Entity<Appointment>(entity =>
        {
            entity.ToTable("Appointments", table => table.HasCheckConstraint(
                "CK_Appointments_Status", "\"Status\" IN ('Booked', 'Cancelled', 'Completed', 'NoShow')"));
            entity.Property(x => x.Status).HasConversion<string>().HasMaxLength(20);
            entity.HasOne<ScheduleSlot>().WithMany()
                .HasForeignKey(x => x.SlotId).OnDelete(DeleteBehavior.Restrict);
            entity.HasOne<Patient>().WithMany()
                .HasForeignKey(x => x.PatientId).OnDelete(DeleteBehavior.Restrict);
            entity.HasIndex(x => x.SlotId).IsUnique().HasFilter("\"Status\" <> 'Cancelled'");
            entity.HasIndex(x => new { x.PatientId, x.BookedAt });
        });

        model.Entity<Encounter>(entity =>
        {
            entity.HasOne<Appointment>().WithOne()
                .HasForeignKey<Encounter>(x => x.AppointmentId).OnDelete(DeleteBehavior.Restrict);
        });

        model.Entity<MedicalAttachment>(entity =>
        {
            entity.HasOne<Encounter>().WithMany()
                .HasForeignKey(x => x.EncounterId).OnDelete(DeleteBehavior.Restrict);
        });

        model.Entity<LabReport>(entity =>
        {
            entity.HasOne<Encounter>().WithMany()
                .HasForeignKey(x => x.EncounterId).OnDelete(DeleteBehavior.Restrict);
        });

        model.Entity<Prescription>(entity =>
        {
            entity.ToTable("Prescriptions", table =>
            {
                table.HasCheckConstraint("CK_Prescriptions_Validity",
                    "\"EndsAt\" IS NULL OR \"EndsAt\" > \"StartsAt\"");
                table.HasCheckConstraint("CK_Prescriptions_RevokedAt",
                    "\"RevokedAt\" IS NULL OR \"RevokedAt\" >= \"IssuedAt\"");
            });
            entity.HasOne<Encounter>().WithMany()
                .HasForeignKey(x => x.EncounterId).OnDelete(DeleteBehavior.Restrict);
        });

        model.Entity<Conversation>(entity =>
        {
            entity.HasOne<Patient>().WithMany()
                .HasForeignKey(x => x.PatientId).OnDelete(DeleteBehavior.Restrict);
            entity.HasOne<Doctor>().WithMany()
                .HasForeignKey(x => x.DoctorId).OnDelete(DeleteBehavior.Restrict);
            entity.HasIndex(x => new { x.PatientId, x.DoctorId }).IsUnique();
        });

        model.Entity<Message>(entity =>
        {
            entity.ToTable("Messages", table => table.HasCheckConstraint(
                "CK_Messages_Author", "\"Author\" IN ('Patient', 'Doctor')"));
            entity.Property(x => x.Author).HasConversion<string>().HasMaxLength(12);
            entity.HasOne<Conversation>().WithMany()
                .HasForeignKey(x => x.ConversationId).OnDelete(DeleteBehavior.Restrict);
            entity.HasIndex(x => new { x.ConversationId, x.SentAt, x.Id });
        });

        model.Entity<AuditEvent>(entity =>
        {
            entity.Property(x => x.Action).HasConversion<string>().HasMaxLength(24);
            entity.Property(x => x.Resource).HasConversion<string>().HasMaxLength(24);
            entity.Property(x => x.Outcome).HasConversion<string>().HasMaxLength(16);
            entity.HasOne<PortalUser>().WithMany()
                .HasForeignKey(x => x.ActorId).OnDelete(DeleteBehavior.Restrict);
            entity.HasOne<Patient>().WithMany()
                .HasForeignKey(x => x.PatientId).OnDelete(DeleteBehavior.Restrict);
            entity.HasIndex(x => x.OccurredAt);
            entity.HasIndex(x => new { x.PatientId, x.OccurredAt });
            entity.HasIndex(x => new { x.ActorId, x.OccurredAt });
        });
    }
}
