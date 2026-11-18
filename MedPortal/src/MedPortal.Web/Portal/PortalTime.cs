using System.Globalization;
using MedPortal.Application.Portal;

namespace MedPortal.Web.Portal;

public sealed class PortalTime(string timeZone)
{
    private static readonly CultureInfo Russian = CultureInfo.GetCultureInfo("ru-RU");
    private readonly TimeZoneInfo _zone = TimeZoneInfo.FindSystemTimeZoneById(timeZone);

    public string ZoneId => _zone.Id;
    public DateTimeOffset Now => DateTimeOffset.UtcNow;
    public DateTimeOffset Local(DateTimeOffset value) => TimeZoneInfo.ConvertTime(value, _zone);
    public string Date(DateTimeOffset value) => Local(value).ToString("d MMMM yyyy", Russian);
    public string Day(DateTimeOffset value) => Local(value).ToString("d MMMM", Russian);
    public string Time(DateTimeOffset value) => Local(value).ToString("HH:mm", Russian);
    public string DateTimeLabel(DateTimeOffset value) => $"{Date(value)}, {Time(value)}";
    public string Input(DateTimeOffset value) => Local(value).ToString("yyyy-MM-ddTHH:mm", CultureInfo.InvariantCulture);

    public DateTimeOffset Parse(string? value)
    {
        if (!DateTime.TryParseExact(value, "yyyy-MM-ddTHH:mm", CultureInfo.InvariantCulture,
            DateTimeStyles.None, out var date) || _zone.IsInvalidTime(date) || _zone.IsAmbiguousTime(date))
            throw new PortalIssue("Укажите однозначную дату и время.");

        return TimeZoneInfo.ConvertTimeToUtc(date, _zone);
    }
}
