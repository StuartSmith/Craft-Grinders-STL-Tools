using System;
using System.IO;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using WPF_TreeView_Example.Services;
using IOPath = System.IO.Path;

namespace WPF_TreeView_Example.UserControlCutMagnetHole
{
    public partial class UserControlStlCutMagnetHole : UserControl
    {
        private string _inputPath;
        private string _outputPath;
        private readonly StlProcessingService _processingService;
        private bool _isBusy;

        public UserControlStlCutMagnetHole()
        {
            InitializeComponent();

            _processingService = new StlProcessingService(msg =>
            {
                Dispatcher.Invoke(() =>
                {
                    StatusTextBlock.Text = msg;
                });
            });
        }

        private async void CutHoleButton_Click(object sender, RoutedEventArgs e)
        {
            if (_isBusy)
            {
                return;
            }

            try
            {
                if (string.IsNullOrWhiteSpace(_inputPath) || !File.Exists(_inputPath))
                {
                    StatusTextBlock.Text = "Error: No valid STL selected";
                    return;
                }

                if (string.IsNullOrWhiteSpace(_outputPath))
                {
                    StatusTextBlock.Text = "Error: Output path not set";
                    return;
                }

                _isBusy = true;
                CutHoleButton.IsEnabled = false;
                StatusTextBlock.Text = "Starting cut operation...";

                bool runWaterTight = RunWaterTightCheckBox.IsChecked == true;
                await Task.Run(() => _processingService.CutMagnetHole(_inputPath, _outputPath, runWaterTight));
            }
            catch (Exception ex)
            {
                StatusTextBlock.Text = "Error: " + ex.Message;
            }
            finally
            {
                _isBusy = false;
                CutHoleButton.IsEnabled = true;
            }
        }

        private void ImportTextBox_Drop(object sender, DragEventArgs e)
        {
            try
            {
                if (!e.Data.GetDataPresent(DataFormats.FileDrop))
                {
                    StatusTextBlock.Text = "Error: Invalid drop data";
                    return;
                }

                var files = (string[])e.Data.GetData(DataFormats.FileDrop);
                if (files == null || files.Length == 0)
                {
                    StatusTextBlock.Text = "Error: No file detected";
                    return;
                }

                string file = files[0];
                if (!file.EndsWith(".stl", StringComparison.OrdinalIgnoreCase))
                {
                    StatusTextBlock.Text = "Error: Only STL files allowed";
                    return;
                }

                _inputPath = file;
                ImportTextBox.Text = file;

                string dir = IOPath.GetDirectoryName(file) ?? Environment.CurrentDirectory;
                string name = IOPath.GetFileNameWithoutExtension(file);
                _outputPath = IOPath.Combine(dir, string.Format("{0}.6.5.stl", name));
                ExportTextBox.Text = _outputPath;

                StatusTextBlock.Text = "STL loaded successfully";
            }
            catch (Exception ex)
            {
                StatusTextBlock.Text = "Drag-drop error: " + ex.Message;
            }
        }

        private void ImportTextBox_PreviewDragOver(object sender, DragEventArgs e)
        {
            e.Handled = true;
            e.Effects = DragDropEffects.Copy;
        }
    }
}
