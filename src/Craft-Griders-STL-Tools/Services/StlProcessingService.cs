using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;

namespace WPF_TreeView_Example.Services
{
    public class StlProcessingService
    {
        private readonly Action<string> _setStatus;

        public StlProcessingService(Action<string> setStatus)
        {
            _setStatus = setStatus ?? (_ => { });
        }

        public void CutMagnetHole(string inputPath, string outputPath, bool runWaterTight)
        {
            string tempDirectory = null;

            try
            {
                var runtimeDirectory = AppContext.BaseDirectory;
                tempDirectory = Path.Combine(Path.GetTempPath(), "CraftGrindersStlTools", Guid.NewGuid().ToString("N"));
                var pythonLibDirectory = Path.Combine(tempDirectory, "PythonLib");
                Directory.CreateDirectory(pythonLibDirectory);

                ExtractEmbeddedResource("WPF_TreeView_Example.PythonLib.cylinder_cut.py", Path.Combine(pythonLibDirectory, "cylinder_cut.py"));
                ExtractEmbeddedResource("WPF_TreeView_Example.PythonLib.repair_until_watertight.py", Path.Combine(pythonLibDirectory, "repair_until_watertight.py"));
                ExtractEmbeddedResource("WPF_TreeView_Example.PythonLib.cylinder_cut.json", Path.Combine(pythonLibDirectory, "cylinder_cut.json"));

                var scriptPath = Path.Combine(pythonLibDirectory, "cylinder_cut.py");
                var pythonExecutable = GetPythonExecutable(runtimeDirectory);

                _setStatus("Installing Python dependencies...");
                RunCommand(pythonExecutable, "-m pip install --upgrade pip trimesh numpy scipy", runtimeDirectory);

                _setStatus("Running cylinder cutter...");
                RunCommand(
                    pythonExecutable,
                    string.Format("\"{0}\" \"{1}\" \"{2}\" --radius 3.25 --height 2.5 --axis z --position bottom", scriptPath, inputPath, outputPath),
                    runtimeDirectory);

                if (runWaterTight)
                {
                    _setStatus("Running water-tight repair...");
                    var repairScriptPath = Path.Combine(pythonLibDirectory, "repair_until_watertight.py");
                    RunCommand(
                        pythonExecutable,
                        string.Format("\"{0}\" \"{1}\" \"{2}\"", repairScriptPath, outputPath, outputPath),
                        runtimeDirectory);
                }

                _setStatus(runWaterTight ? "Done: Hole created and mesh repaired" : "Done: Hole created successfully");
            }
            catch (Exception ex)
            {
                _setStatus("Error: " + ex.Message);
            }
            finally
            {
                if (!string.IsNullOrEmpty(tempDirectory) && Directory.Exists(tempDirectory))
                {
                    try
                    {
                        Directory.Delete(tempDirectory, true);
                    }
                    catch
                    {
                    }
                }
            }
        }

        public void MakeWaterTight(string inputPath, string outputPath)
        {
            string tempDirectory = null;

            try
            {
                var runtimeDirectory = AppContext.BaseDirectory;
                tempDirectory = Path.Combine(Path.GetTempPath(), "CraftGrindersStlTools", Guid.NewGuid().ToString("N"));
                var pythonLibDirectory = Path.Combine(tempDirectory, "PythonLib");
                Directory.CreateDirectory(pythonLibDirectory);

                ExtractEmbeddedResource("WPF_TreeView_Example.PythonLib.repair_until_watertight.py", Path.Combine(pythonLibDirectory, "repair_until_watertight.py"));

                var pythonExecutable = GetPythonExecutable(runtimeDirectory);

                _setStatus("Installing Python dependencies...");
                RunCommand(pythonExecutable, "-m pip install --upgrade pip trimesh numpy scipy", runtimeDirectory);

                _setStatus("Repairing STL to be water tight...");
                var repairScriptPath = Path.Combine(pythonLibDirectory, "repair_until_watertight.py");
                RunCommand(
                    pythonExecutable,
                    string.Format("\"{0}\" \"{1}\" \"{2}\"", repairScriptPath, inputPath, outputPath),
                    runtimeDirectory);

                _setStatus("Done: STL repaired successfully");
            }
            catch (Exception ex)
            {
                _setStatus("Error: " + ex.Message);
            }
            finally
            {
                if (!string.IsNullOrEmpty(tempDirectory) && Directory.Exists(tempDirectory))
                {
                    try
                    {
                        Directory.Delete(tempDirectory, true);
                    }
                    catch
                    {
                    }
                }
            }
        }

        private static string GetPythonExecutable(string runtimeDirectory)
        {
            var envDirectory = Path.Combine(runtimeDirectory, ".venv");

            if (!Directory.Exists(envDirectory))
            {
                RunCommand("python", string.Format("-m venv \"{0}\"", envDirectory), runtimeDirectory);
            }

            var pythonExecutable = Path.Combine(envDirectory, "Scripts", "python.exe");
            if (!File.Exists(pythonExecutable))
            {
                pythonExecutable = Path.Combine(envDirectory, "bin", "python");
            }

            if (!File.Exists(pythonExecutable))
            {
                throw new FileNotFoundException("Python environment was not created successfully.");
            }

            return pythonExecutable;
        }

        private static void ExtractEmbeddedResource(string resourceName, string destinationPath)
        {
            var assembly = Assembly.GetExecutingAssembly();
            using (var resourceStream = assembly.GetManifestResourceStream(resourceName))
            {
                if (resourceStream == null)
                {
                    throw new FileNotFoundException(string.Format("Embedded resource '{0}' was not found.", resourceName));
                }

                var destinationDirectory = Path.GetDirectoryName(destinationPath);
                if (!string.IsNullOrEmpty(destinationDirectory))
                {
                    Directory.CreateDirectory(destinationDirectory);
                }

                using (var fileStream = File.Create(destinationPath))
                {
                    resourceStream.CopyTo(fileStream);
                }
            }
        }

        private static void RunCommand(string executable, string arguments, string workingDirectory)
        {
            var process = new Process
            {
                StartInfo = new ProcessStartInfo
                {
                    FileName = executable,
                    Arguments = arguments,
                    WorkingDirectory = workingDirectory,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    UseShellExecute = false,
                    CreateNoWindow = true
                }
            };

            process.Start();
            string stdout = process.StandardOutput.ReadToEnd();
            string stderr = process.StandardError.ReadToEnd();
            process.WaitForExit();

            if (process.ExitCode != 0)
            {
                throw new InvalidOperationException(string.Format("Command failed ({0}): {1}{2}{3}", process.ExitCode, stderr, Environment.NewLine, stdout));
            }
        }
    }
}
