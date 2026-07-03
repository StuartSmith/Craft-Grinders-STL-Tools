using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Data;
using System.Windows.Documents;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Navigation;
using System.Windows.Shapes;
using System.Windows.Interop;
using System.Runtime.InteropServices;
using WPF_TreeView_Example.TreeView.DataModel;

namespace WPF_TreeView_Example
{
    /// <summary>
    /// Interaction logic for MainWindow.xaml
    /// </summary>
    public partial class MainWindow : Window
    {
        private const int DWMWA_CAPTION_COLOR = 35;
        private const int DWMWA_TEXT_COLOR = 36;

        [DllImport("dwmapi.dll")]
        private static extern int DwmSetWindowAttribute(IntPtr hwnd, int dwAttribute, ref int pvAttribute, int cbAttribute);

        List<ActionUI> ActionUIs = new List<ActionUI>();
        public MainWindow()
        {
            InitializeComponent();

            this.SourceInitialized += MainWindow_SourceInitialized;

            this.TreeViewTool.ActionToDisplayChanged = ChangeActionControl;


            ActionUIs.Add(new ActionUI() { ClassName = "UserControlStlCutMagnetHole", uiElement = new UserControlCutMagnetHole.UserControlStlCutMagnetHole() });
            ActionUIs.Add(new ActionUI() { ClassName = "UserControlStlMakeWaterTight", uiElement = new UserControlWakeWaterTight.UserControlStlMakeWaterTight() });
        }

        private void MainWindow_SourceInitialized(object sender, EventArgs e)
        {
            try
            {
                var hwnd = new WindowInteropHelper(this).Handle;

                // COLORREF is 0x00BBGGRR. This value is a medium blue caption color.
                int blueCaptionColor = 0x00D58B00;
                int whiteTextColor = 0x00FFFFFF;

                DwmSetWindowAttribute(hwnd, DWMWA_CAPTION_COLOR, ref blueCaptionColor, Marshal.SizeOf<int>());
                DwmSetWindowAttribute(hwnd, DWMWA_TEXT_COLOR, ref whiteTextColor, Marshal.SizeOf<int>());
            }
            catch
            {
                // Ignore if unsupported by OS/theme.
            }
        }


        public void ChangeActionControl(ActionToDisplay actionToDisplay)
        {
            this.ComponentGrid.Children.Clear();
            if (actionToDisplay == null)
                return;

            if (string.IsNullOrEmpty(actionToDisplay.ClassName))
                return;


            var Query = from actionUI in ActionUIs
                        where actionUI.ClassName == actionToDisplay.ClassName
                        select actionUI;

            if (Query.Count() == 0)
            {
                MessageBox.Show("Could not find Action UI for " + actionToDisplay.ClassName);
                throw new Exception(string.Format("Could not find  Class Name {0} in collection", actionToDisplay.ClassName));
            }


            this.ComponentGrid.Children.Add(Query.First().uiElement);

        }


    }
}

