using Mutagen.Bethesda;
using Mutagen.Bethesda.Plugins;
using Mutagen.Bethesda.Plugins.Binary.Parameters;
using Mutagen.Bethesda.Plugins.Records;
using Mutagen.Bethesda.Skyrim;
using Mutagen.Bethesda.Strings;
using System.Text;
using System.Text.Json;

var utf = new MutagenEncodingWrapper(new UTF8Encoding(false, true));
SkyrimMod Load(string file) => SkyrimMod.CreateFromBinary(new ModPath(Path.GetFullPath(file)), SkyrimRelease.SkyrimSE,
    new BinaryReadParameters { ThrowOnUnknownSubrecord = true, StringsParam = new StringsReadParameters { NonLocalizedEncodingOverride = utf } });
void Validate(SkyrimMod mod)
{
    if (!mod.IsSmallMaster || mod.ModHeader.Flags.HasFlag(SkyrimModHeader.HeaderFlag.Localized)) throw new InvalidDataException("Expected inline ESPFE");
    var seen = new HashSet<FormKey>();
    foreach (var record in mod.EnumerateMajorRecords())
    {
        var key = record.FormKey;
        if (!seen.Add(key) || (key.ModKey == mod.ModKey && key.ID > 4095))
            throw new InvalidDataException($"Invalid FormKey {key}");
    }
    foreach (var link in mod.EnumerateMajorRecords().SelectMany(x => x.EnumerateFormLinks()))
        if (!link.IsNull && link.FormKey.ModKey == mod.ModKey && !seen.Contains(link.FormKey))
            throw new InvalidDataException($"Missing local link {link.FormKey}");
}
Npc Override(SkyrimMod voice, SkyrimMod master, bool sync)
{
    var npc = voice.Npcs.Single();
    var original = master.Npcs.Single(n => n.FormKey == npc.FormKey);
    if (!voice.VoiceTypes.Any(v => v.FormKey == npc.Voice.FormKey)) throw new InvalidDataException("Expected local voice type");
    var expected = original.DeepCopy();
    expected.Voice.SetTo(npc.Voice.FormKey);
    if (sync) voice.Npcs.Set(expected);
    else if (!expected.Equals(npc)) throw new InvalidDataException("Unexpected NPC changes beyond voice");
    return expected;
}
if (args[0] == "audit")
{
    var loaded = new Dictionary<ModKey, SkyrimMod>();
    var seen = new HashSet<FormKey>();
    var editors = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    foreach (var path in args.Skip(1))
    {
        var mod = Load(path);
        Validate(mod);
        loaded.Add(mod.ModKey, mod);
        FormKey? allowed = null;
        if (path.EndsWith("_Voice.esp", StringComparison.OrdinalIgnoreCase))
        {
            var parent = ModKey.FromNameAndExtension(Path.GetFileName(path)[..^10] + ".esp");
            allowed = Override(mod, loaded[parent], false).FormKey;
        }
        foreach (var r in mod.EnumerateMajorRecords())
        {
            if (r.FormKey == allowed) continue;
            if (!seen.Add(r.FormKey) || (r.EditorID is { Length: > 0 } id && !editors.Add(id)))
                throw new InvalidDataException($"Review override or collision {r.FormKey}");
            if (r is PlacedNpc placed) Console.WriteLine($"{r.FormKey} {placed.Placement?.Position}");
        }
    }
    return;
}
var input = Load(args[1]);
var output = Path.GetFullPath(args[2]);
if (Path.GetFileName(output) != input.ModKey.FileName.String || File.Exists(output)) throw new IOException("Use a fresh destination with the same plugin name");
using var doc = JsonDocument.Parse(File.ReadAllText(args[3]));
var cfg = doc.RootElement;
string Get(string key) => cfg.GetProperty(key).GetString()!;
if (args[0] == "main")
{
    var actor = input.Npcs.Single(x => x.EditorID == Get("actor"));
    actor.Name = Get("name");
    var outfit = input.Outfits.Single(x => x.EditorID == Get("outfit"));
    actor.DefaultOutfit.SetTo(outfit.FormKey);
    actor.Items ??= new();
    if (cfg.GetProperty("inventory").GetBoolean()) foreach (var armor in outfit.Items!)
        {
            if (!actor.Items.Any(i => i.Item.Item.FormKey == armor.FormKey))
                actor.Items.Add(new ContainerEntry { Item = new ContainerItem { Item = armor.FormKey.ToLink<IItemGetter>(), Count = 1 } });
        }
    var spawn = input.EnumerateMajorRecords().OfType<PlacedNpc>().Single(x => x.Base.FormKey == actor.FormKey);
    var p = cfg.GetProperty("position").EnumerateArray().Select(x => x.GetSingle()).ToArray();
    spawn.Placement!.Position = new(p[0], p[1], p[2]);
}
else if (args[0] == "voice")
{
    if (!input.ModHeader.MasterReferences.Any(m => m.Master.FileName.String == Get("master"))) throw new InvalidDataException("Missing follower master");
    var parent = Load(Path.Combine(Path.GetDirectoryName(output)!, Get("master")));
    Override(input, parent, true);
    var planned = cfg.GetProperty("lines").EnumerateArray().Select(row => row.GetProperty("info").GetUInt32()).ToHashSet();
    var actual = input.DialogTopics.SelectMany(t => t.Responses).Where(r => r.FormKey.ModKey == input.ModKey).Select(r => r.FormKey.ID);
    if (!planned.SetEquals(actual)) throw new InvalidDataException("Incomplete local INFO coverage");
    foreach (var row in cfg.GetProperty("lines").EnumerateArray())
    {
        var topic = input.DialogTopics.Single(t => t.EditorID == row.GetProperty("topic").GetString());
        if (!input.Quests.Any(q => q.FormKey == topic.Quest.FormKey && q.EditorID == row.GetProperty("quest").GetString())) throw new InvalidDataException("Quest mismatch");
        if (!input.VoiceTypes.Any(v => v.EditorID == row.GetProperty("voice_type").GetString() && v.FormKey == input.Npcs.Single().Voice.FormKey)) throw new InvalidDataException("Voice mismatch");
        var response = topic.Responses.Single(r => r.FormKey.ID == row.GetProperty("info").GetUInt32() && r.FormKey.ModKey == input.ModKey);
        var line = response.Responses.Single();
        if (line.ResponseNumber != 1) throw new InvalidDataException("Expected response 1");
        var emotion = row.GetProperty("emotion").GetString();
        if (!string.IsNullOrEmpty(emotion)) line.Emotion = Enum.Parse<Emotion>(emotion);
        line.Text = row.GetProperty("text").GetString()!;
    }
}
else throw new ArgumentException("main | voice | audit");
Validate(input);
input.BeginWrite.ToPath(output).WithNoLoadOrder().WithEmbeddedEncodings(new Mutagen.Bethesda.Plugins.Binary.Streams.EncodingBundle(utf, utf)).Write();
var result = Load(output);
Validate(result);
if (args[0] == "main" && result.Npcs.Single(x => x.EditorID == Get("actor")).Name?.String != Get("name")) throw new InvalidDataException("Name round trip failed");
if (args[0] == "voice")
{
    var written = result.DialogTopics.SelectMany(t => t.Responses).Where(r => r.FormKey.ModKey == result.ModKey).ToDictionary(r => r.FormKey.ID);
    foreach (var row in cfg.GetProperty("lines").EnumerateArray())
        if (written[row.GetProperty("info").GetUInt32()].Responses.Single().Text?.String != row.GetProperty("text").GetString())
            throw new InvalidDataException("Subtitle round trip failed");
}
