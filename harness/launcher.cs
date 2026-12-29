using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

class Launcher {
    [STAThread]
    static int Main(string[] args) {
        bool check = args.Length == 1 && args[0] == "--check";
        try {
            string app = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "app");
            var start = new ProcessStartInfo {
                FileName = Path.Combine(app, "runtime", "python.exe"),
                Arguments = @"-I -B src\gui.py " + (check ? "--check" : "--launch"),
                WorkingDirectory = app, UseShellExecute = false, CreateNoWindow = true,
                RedirectStandardError = true
            };
            start.EnvironmentVariables["TCL_LIBRARY"] = Path.Combine(app, @"runtime\tcl\tcl8.6");
            start.EnvironmentVariables["TK_LIBRARY"] = Path.Combine(app, @"runtime\tcl\tk8.6");
            using (var process = Process.Start(start)) {
                string error = process.StandardError.ReadToEnd();
                process.WaitForExit();
                if (process.ExitCode == 0) return 0;
                throw new Exception(error);
            }
        } catch (Exception e) {
            if (!check) MessageBox.Show("Extraia o ZIP inteiro e mantenha a pasta app ao lado do executável.\n\n" +
                e.Message, "Mod Butler", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
