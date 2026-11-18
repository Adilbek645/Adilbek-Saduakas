using MedPortal.Application.Portal;
using MedPortal.Domain;
using MedPortal.Infrastructure.Persistence;
using Microsoft.EntityFrameworkCore;

namespace MedPortal.Infrastructure.Portal;

internal sealed class AttachmentAccess(PortalDbContext db, PortalData data)
{
    public async Task<AttachmentDownload> DownloadAsync(Guid actor, bool isDoctor, Guid attachment, CancellationToken ct)
    {
        var row = await (from file in db.MedicalAttachments.AsNoTracking()
                         join visit in db.Encounters on file.EncounterId equals visit.Id
                         join owner in data.Owners on visit.AppointmentId equals owner.Appointment.Id
                         where file.Id == attachment && (isDoctor ? owner.Slot.DoctorId == actor
                             : owner.Appointment.PatientId == actor)
                         select new { File = file, owner.Appointment.PatientId }).SingleOrDefaultAsync(ct);
        if (row is null)
            throw await data.DenyAsync(actor, AuditAction.Download, AuditResource.Attachment, attachment, ct);

        var download = data.Download(row.File);
        data.Audit(actor, AuditAction.Download, AuditResource.Attachment, attachment, row.PatientId);
        await db.SaveChangesAsync(ct);
        return download;
    }
}
