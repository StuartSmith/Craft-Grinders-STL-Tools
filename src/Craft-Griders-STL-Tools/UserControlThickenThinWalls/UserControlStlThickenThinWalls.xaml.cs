using System;
using System.Globalization;
using System.IO;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using WPF_TreeView_Example.Services;
using IOPath = System.IO.Path;

namespace WPF_TreeView_Example.UserControlThickenThinWalls
{
    public partial class UserControlStlThickenThinWalls : UserControl
    {
        private string _inputPath;
        private string _outputPath;
        private readonly StlProcessingService _processingService;
        private bool _isBusy;

        public UserControlStlThickenThinWalls()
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

        private async void ThickenButton_Click(object sender, RoutedEventArgs e)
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

                if (!double.TryParse(MinThicknessTextBox.Text, NumberStyles.Float, CultureInfo.InvariantCulture, out double minThickness) || minThickness <= 0)
                {
                    StatusTextBlock.Text = "Error: Minimum thickness must be a positive number";
                    return;
                }

                if (string.IsNullOrWhiteSpace(_outputPath))
                {
                    string dir = IOPath.GetDirectoryName(_inputPath) ?? Environment.CurrentDirectory;
                    string name = IOPath.GetFileNameWithoutExtension(_inputPath);
                    _outputPath = IOPath.Combine(dir, string.Format("{0}.thickened.stl", name));
                    ExportTextBox.Text = _outputPath;
                }

                _isBusy = true;
                ThickenButton.IsEnabled = false;
                StatusTextBlock.Text = "Starting thin-wall analysis...";

                await Task.Run(() => _processingService.ThickenThinWalls(_inputPath, _outputPath, minThickness, 40000));
            }
            catch (Exception ex)
            {
                StatusTextBlock.Text = "Error: " + ex.Message;
            }
            finally
            {
                _isBusy = false;
                ThickenButton.IsEnabled = true;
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
                _outputPath = IOPath.Combine(dir, string.Format("{0}.thickened.stl", name));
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
            e.Effects = DragDropEffects.Copy;
        }
    }
}
