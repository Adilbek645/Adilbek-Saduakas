using FluentValidation;
using MedPortal.Domain;

namespace MedPortal.Application.Validation;

public sealed class ScheduleSlotValidator : AbstractValidator<ScheduleSlot>
{
    public ScheduleSlotValidator()
    {
        RuleFor(slot => slot.DoctorId).NotEmpty();
        RuleFor(slot => slot.StartsAt).NotEmpty();
        RuleFor(slot => slot.EndsAt)
            .GreaterThan(slot => slot.StartsAt)
            .WithMessage("Время окончания слота должно быть позже времени начала.");
    }
}
