using System.Globalization;
using MedPortal.Domain;

namespace MedPortal.Web.Portal;

public static class PortalLabels
{
    public static string Appointment(AppointmentStatus status) => status switch
    {
        AppointmentStatus.Booked => "Запланирован",
        AppointmentStatus.Cancelled => "Отменён",
        AppointmentStatus.Completed => "Завершён",
        AppointmentStatus.NoShow => "Не состоялся",
        _ => throw new ArgumentOutOfRangeException(nameof(status))
    };

    public static string Lab(ReferenceFlag flag) => flag switch
    {
        ReferenceFlag.WithinRange => "В референсе",
        ReferenceFlag.BelowRange => "Ниже референса",
        ReferenceFlag.AboveRange => "Выше референса",
        _ => "Без референса"
    };

    public static string Number(decimal value) =>
        value.ToString("0.############################", CultureInfo.GetCultureInfo("ru-RU"));

    public static string Bounds(LabReading item) => (item.ReferenceLow, item.ReferenceHigh) switch
    {
        ({ } low, { } high) => $"{Number(low)}–{Number(high)}",
        ({ } low, _) => $"от {Number(low)}",
        (_, { } high) => $"до {Number(high)}",
        _ => "—"
    };

    public static string Action(AuditAction action) => action switch
    {
        AuditAction.Read => "Просмотр",
        AuditAction.Create => "Создание",
        AuditAction.Update => "Изменение",
        AuditAction.Download => "Скачивание",
        AuditAction.ChangeAccess => "Изменение доступа",
        _ => action.ToString()
    };

    public static string Resource(AuditResource resource) => resource switch
    {
        AuditResource.PatientRecord => "Медкарта",
        AuditResource.Appointment => "Приём",
        AuditResource.Encounter => "Заключение",
        AuditResource.Attachment => "Вложение",
        AuditResource.LabReport => "Анализ",
        AuditResource.Prescription => "Рецепт",
        AuditResource.Conversation => "Переписка",
        AuditResource.Account => "Аккаунт",
        AuditResource.Schedule => "Расписание",
        AuditResource.AuditLog => "Аудит",
        _ => resource.ToString()
    };
}
