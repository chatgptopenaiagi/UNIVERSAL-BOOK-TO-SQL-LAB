// Build beside the official BibleFileLib.dll using the .NET Framework C# compiler.
using System;
using System.IO;
using System.Text.RegularExpressions;
using WordSend;

class HaiolaConvert {
    public static int Main(string[] args) {
        if (args.Length != 2) return 2;
        var id = Regex.Match(File.ReadAllText(args[0]), @"(?m)^\\id\s+(\S+)");
        if (!id.Success) return 2;
        SFConverter.jobIni = new XMLini(Path.GetFullPath("joboptions.xml"));
        var options = new Options(Path.GetFullPath("options.xml"));
        options.allowedBookList = id.Groups[1].Value;
        SFConverter.scripture = new Scriptures(options);
        SFConverter.ProcessFilespec(args[0]);
        SFConverter.scripture.WriteUSFX(args[1]);
        return File.Exists(args[1]) ? 0 : 1;
    }
}
