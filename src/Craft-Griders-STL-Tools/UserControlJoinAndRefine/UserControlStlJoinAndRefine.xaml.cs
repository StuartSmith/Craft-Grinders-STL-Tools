using System;
using System.IO;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using WPF_TreeView_Example.Services;
using IOPath = System.IO.Path;

namespace WPF_TreeView_Example.UserControlJoinAndRefine
{
    public partial class UserControlStlJoinAndRefine : UserControl
    {
        private string _bodyPath;
        private string _accessoryPath;
        private string _outputPath;
        private readonly StlProcessingService _processingService;
        private bool _isBusy;

        public UserControlStlJoinAndRefine()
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

        private async void JoinAndRefineButton_Click(object sender, RoutedEventArgs e)
        {
            if (_isBusy)
            {
                return;
            }

            try
            {
                if (string.IsNullOrWhiteSpace(_bodyPath) || !File.Exists(_bodyPath))
                {
                    StatusTextBlock.Text = "Error: No valid body STL selected";
                    return;
                }

                if (!string.IsNullOrWhiteSpace(_accessoryPath) && !File.Exists(_accessoryPath))
                {
                    StatusTextBlock.Text = "Error: Accessory STL path is invalid";
                    return;
                }

                if (!int.TryParse(SubdivideTextBox.Text, out int subdivideIterations) || subdivideIterations < 0)
                {
                    StatusTextBlock.Text = "Error: Subdivision passes must be a non-negative integer";
                    return;
                }

                if (string.IsNullOrWhiteSpace(_outputPath))
                {
                    string dir = IOPath.GetDirectoryName(_bodyPath) ?? Environment.CurrentDirectory;
                    string name = IOPath.GetFileNameWithoutExtension(_bodyPath);
                    _outputPath = IOPath.Combine(dir, string.Format("{0}.joined-refined.stl", name));
                    ExportTextBox.Text = _outputPath;
                }

                _isBusy = true;
                JoinAndRefineButton.IsEnabled = false;
                StatusTextBlock.Text = "Starting join & refine...";

                bool unionAll = UnionAllCheckBox.IsChecked == true;
                await Task.Run(() => _processingService.JoinAndRefine(_bodyPath, _accessoryPath, _outputPath, subdivideIterations, unionAll));
            }
            catch (Exception ex)
            {
                StatusTextBlock.Text = "Error: " + ex.Message;
            }
            finally
            {
                _isBusy = false;
                JoinAndRefineButton.IsEnabled = true;
            }
        }

        private void BodyImportTextBox_Drop(object sender, DragEventArgs e)
        {
            string file = GetDroppedStlPath(e);
            if (file == null)
            {
                return;
            }

            _bodyPath = file;
            BodyImportTextBox.Text = file;

            string dir = IOPath.GetDirectoryName(file) ?? Environment.CurrentDirectory;
            string name = IOPath.GetFileNameWithoutExtension(file);
            _outputPath = IOPath.Combine(dir, string.Format("{0}.joined-refined.stl", name));
            ExportTextBox.Text = _outputPath;

            StatusTextBlock.Text = "Body STL loaded successfully";
        }

        private void AccessoryImportTextBox_Drop(object sender, DragEventArgs e)
        {
            string file = GetDroppedStlPath(e);
            if (file == null)
            {
                return;
            }

            _accessoryPath = file;
            AccessoryImportTextBox.Text = file;

            StatusTextBlock.Text = "Accessory STL loaded successfully";
        }

        private string GetDroppedStlPath(DragEventArgs e)
        {
            try
            {
                if (!e.Data.GetDataPresent(DataFormats.FileDrop))
                {
                    StatusTextBlock.Text = "Error: Invalid drop data";
                    return null;
                }

                var files = (string[])e.Data.GetData(DataFormats.FileDrop);
                if (files == null || files.Length == 0)
                {
                    StatusTextBlock.Text = "Error: No file detected";
                    return null;
                }

                string file = files[0];
                if (!file.EndsWith(".stl", StringComparison.OrdinalIgnoreCase))
                {
                    StatusTextBlock.Text = "Error: Only STL files allowed";
                    return null;
                }

                return file;
            }
            catch (Exception ex)
            {
                StatusTextBlock.Text = "Drag-drop error: " + ex.Message;
                return null;
            }
        }

        private void ImportTextBox_PreviewDragOver(object sender, DragEventArgs e)
        {
            e.Effects = DragDropEffects.Copy;
        }
    }
}
