using FluentValidation;
using MedPortal.Application.Portal;
using MedPortal.Application.Privacy;
using MedPortal.Domain;
using MedPortal.Infrastructure.Persistence;
using Microsoft.EntityFrameworkCore;
using Npgsql;

namespace MedPortal.Infrastructure.Portal;

internal sealed class MessagingPortal(PortalDbContext db, PortalData data, IValidator<string> validator) : IMessagingPortal
{
    public async Task<Inbox> ReadAsync(Guid actor, bool isDoctor, Guid? thread, CancellationToken ct)
    {
        var author = isDoctor ? MessageAuthor.Doctor : MessageAuthor.Patient;
        var rows = await ParticipantThreads(actor, isDoctor).Select(c => new
        {
            Thread = c,
            Last = db.Messages.Where(m => m.ConversationId == c.Id).Max(m => (DateTimeOffset?)m.SentAt),
            Unread = db.Messages.Any(m => m.ConversationId == c.Id && m.Author != author && m.ReadAt == null)
        }).OrderByDescending(x => x.Last ?? x.Thread.CreatedAt).ToListAsync(ct);
        var selected = thread is null ? null : rows.SingleOrDefault(x => x.Thread.Id == thread);
        if (thread is { } id && selected is null)
            throw await data.DenyAsync(actor, AuditAction.Read, AuditResource.Conversation, id, ct);

        var contacts = await ContactsAsync(actor, isDoctor, ct);
        var participantIds = rows.Select(x => isDoctor ? x.Thread.PatientId : x.Thread.DoctorId).ToArray();
        var names = await NamesAsync(participantIds, isDoctor, ct);
        var threads = rows.Select(x => new ThreadView(x.Thread.Id,
            names[isDoctor ? x.Thread.PatientId : x.Thread.DoctorId], x.Unread, x.Last)).ToArray();
        IReadOnlyList<MessageView> messages = [];
        if (selected is not null)
        {
            var query = db.Messages.Where(m => m.ConversationId == selected.Thread.Id);
            await using var transaction = await db.Database.BeginTransactionAsync(ct);
            var now = data.Now;
            var loaded = await query.AsNoTracking().OrderBy(m => m.SentAt).ThenBy(m => m.Id).ToListAsync(ct);
            messages = loaded.Select(m => new MessageView(m.Author == author,
                data.Read<string>(ClinicalFields.MessageBody, m.Id, m.BodyCiphertext), m.SentAt)).ToArray();
            var unreadIds = loaded.Where(m => m.Author != author && m.ReadAt == null).Select(m => m.Id).ToArray();
            if (unreadIds.Length > 0)
                await query.Where(m => unreadIds.Contains(m.Id) && m.ReadAt == null)
                    .ExecuteUpdateAsync(setters => setters.SetProperty(m => m.ReadAt, now), ct);
            data.Audit(actor, AuditAction.Read, AuditResource.Conversation, selected.Thread.Id, selected.Thread.PatientId);
            await db.SaveChangesAsync(ct);
            await transaction.CommitAsync(ct);
        }
        else
        {
            data.Audit(actor, AuditAction.Read, AuditResource.Conversation, null, isDoctor ? null : actor);
            await db.SaveChangesAsync(ct);
        }
        return new Inbox(threads, contacts,
            selected is null ? null : threads.Single(x => x.Id == selected.Thread.Id) with { Unread = false }, messages);
    }

    public async Task<Guid> StartAsync(Guid actor, bool isDoctor, Guid contact, CancellationToken ct)
    {
        var patient = isDoctor ? contact : actor;
        var doctor = isDoctor ? actor : contact;
        var existing = db.Conversations.AsNoTracking().Where(c => c.PatientId == patient && c.DoctorId == doctor);
        var current = await existing.Select(c => (Guid?)c.Id).SingleOrDefaultAsync(ct);
        if (current is { } id)
            return id;
        if (!await data.Owners.AnyAsync(x => x.Slot.DoctorId == doctor && x.Appointment.PatientId == patient &&
            x.Appointment.Status != AppointmentStatus.Cancelled, ct))
            throw await data.DenyAsync(actor, AuditAction.Create, AuditResource.Conversation, contact, ct);

        var conversation = new Conversation { PatientId = patient, DoctorId = doctor, CreatedAt = data.Now };
        db.Conversations.Add(conversation);
        data.Audit(actor, AuditAction.Create, AuditResource.Conversation, conversation.Id, patient);
        try
        {
            await db.SaveChangesAsync(ct);
            return conversation.Id;
        }
        catch (DbUpdateException ex) when (ex.InnerException is PostgresException
            { SqlState: PostgresErrorCodes.UniqueViolation, ConstraintName: "IX_Conversations_PatientId_DoctorId" })
        {
            db.ChangeTracker.Clear();
            return await existing.Select(c => c.Id).SingleAsync(ct);
        }
    }

    public async Task SendAsync(Guid actor, bool isDoctor, Guid thread, string body, CancellationToken ct)
    {
        var conversation = await ParticipantThreads(actor, isDoctor).SingleOrDefaultAsync(c => c.Id == thread, ct);
        if (conversation is null)
            throw await data.DenyAsync(actor, AuditAction.Create, AuditResource.Conversation, thread, ct);
        await PortalData.ValidateAsync(validator, body, ct);
        var id = Guid.NewGuid();
        db.Messages.Add(new Message
        {
            Id = id, ConversationId = thread, Author = isDoctor ? MessageAuthor.Doctor : MessageAuthor.Patient,
            SentAt = data.Now, BodyCiphertext = data.Write(ClinicalFields.MessageBody, id, body)
        });
        data.Audit(actor, AuditAction.Create, AuditResource.Conversation, thread, conversation.PatientId);
        await db.SaveChangesAsync(ct);
    }

    private IQueryable<Conversation> ParticipantThreads(Guid actor, bool isDoctor) => db.Conversations.AsNoTracking()
        .Where(c => isDoctor ? c.DoctorId == actor : c.PatientId == actor);

    private async Task<IReadOnlyList<Choice>> ContactsAsync(Guid actor, bool isDoctor, CancellationToken ct)
    {
        var ids = await data.Owners.Where(x => x.Appointment.Status != AppointmentStatus.Cancelled &&
                (isDoctor ? x.Slot.DoctorId == actor : x.Appointment.PatientId == actor))
            .Select(x => isDoctor ? x.Appointment.PatientId : x.Slot.DoctorId).Distinct().ToArrayAsync(ct);
        var names = await NamesAsync(ids, isDoctor, ct);
        return names.OrderBy(pair => pair.Value).Select(pair => new Choice(pair.Key, pair.Value)).ToArray();
    }

    private async Task<Dictionary<Guid, string>> NamesAsync(Guid[] ids, bool isDoctor, CancellationToken ct) =>
        isDoctor ? await data.PatientNamesAsync(ids, ct)
            : await db.Doctors.AsNoTracking().Where(d => ids.Contains(d.Id))
                .ToDictionaryAsync(d => d.Id, d => d.DisplayName, ct);
}
