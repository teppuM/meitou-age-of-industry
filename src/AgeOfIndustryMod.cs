using Meitou.Game.Ui;
using Meitou.Localisation;
using Meitou.Modding;

namespace AgeOfIndustry;

/// <summary>
/// The mod's entry: the unlocks while the game data loads (<see cref="Unlocks"/>), and the names and descriptions of its own records in the
/// player's language (<see cref="RecordTexts"/>).
/// </summary>
public sealed class AgeOfIndustryMod : IMod, IModDataPhase
{
    public const string ModId = "age-of-industry";

    /// <summary>
    /// Nothing in the first pass: the check waits until every other mod's changes are merged.
    /// </summary>
    public void EditData(ModDataContext context)
    {
    }

    public void EditLateData(ModDataContext context) => Unlocks.Apply(context);

    public void Initialize(ModContext context)
    {
        context.AddTranslations("age_of_industry");
        context.AddUi(new RecordTexts(context));
    }
}

/// <summary>
/// The texts of the mod's own records in the player's language. No data file translates a record a mod adds, so the engine's shown text hook
/// answers them from the catalogue, locale/&lt;code&gt;/LC_MESSAGES/age_of_industry.po; English keeps the record's own text.
/// </summary>
sealed class RecordTexts(ModContext context) : IUiExtension
{
    const string Suffix = "-AgeOfIndustry.mod";

    public string Id => AgeOfIndustryMod.ModId;

    public void Register(UiRegistration registration) => registration.AddText(Shown);

    string? Shown(ShownTextContext shown)
    {
        if (shown.Kind != ShownTextKind.Record || !shown.Key.EndsWith(Suffix, StringComparison.Ordinal)) return null;
        if (context.Data.Find(shown.Key) is not { } record) return null;
        string english = shown.Field.Equals("name", StringComparison.OrdinalIgnoreCase) ? record.BaseName : record.GetString(shown.Field, "");
        if (english.Length == 0) return null;
        string translated = context.Tr(english);
        return string.Equals(translated, english, StringComparison.Ordinal) ? null : translated;
    }
}
