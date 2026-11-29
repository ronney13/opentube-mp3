// OpenTube MP3 - instalador moderno (bootstrapper WPF que incorpora o MSI).
// Compilado com o csc do .NET Framework 4.x: roda em qualquer Windows 10/11.
using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Data;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Microsoft.Win32;
using WinForms = System.Windows.Forms;

namespace OpenTubeMP3.Setup
{
    internal enum Step { Welcome, License, Options, Progress, Finish, Error }

    internal class InstallerWindow : Window
    {
        // ProductCode atual do MSI. O UpgradeCode e estavel: a deteccao/desinstalacao
        // consulta primeiro os produtos registrados com ele, para continuar funcionando
        // mesmo quando o ProductCode mudar em versoes futuras (exigido pelo MajorUpgrade).
        private const string ProductCode = "{9A3F6C18-2B54-4E70-A6D1-5F8C3B2E9A74}";
        private const string UpgradeCode = "{6D4B8E2F-91C7-4A5D-8F3B-2E6C9D1A7B54}";
        private const string AppExe = "OpenTube MP3.exe";
        private const string MsiResource = "Payload.msi";
        private const string LicenseResource = "License.txt";

        // Pincéis compartilhados: mudar a cor atualiza toda a interface na hora.
        private static readonly SolidColorBrush Accent = Brush("#5B5BD6");
        private static readonly SolidColorBrush AccentDark = Brush("#4F46E5");
        private static readonly SolidColorBrush TextBrush = Brush("#1F2937");
        private static readonly SolidColorBrush MutedBrush = Brush("#6B7280");
        private static readonly SolidColorBrush BorderBrushLight = Brush("#E5E7EB");
        private static readonly SolidColorBrush LightBrush = Brush("#F8FAFC");
        private static readonly SolidColorBrush CardBrush = Brush("#FFFFFF");
        private static readonly SolidColorBrush ShellBorder = Brush("#D6DCE8");
        private static readonly SolidColorBrush DividerBrush = Brush("#EEF1F6");
        private static readonly SolidColorBrush SuccessBrush = Brush("#16A34A");
        private static readonly SolidColorBrush ErrorBrush = Brush("#DC2626");

        private Grid _content;
        private TextBlock _title;
        private TextBlock _subtitle;
        private Button _backBtn;
        private Button _nextBtn;
        private Button _cancelBtn;
        private Step _step;
        private bool _uninstallMode;
        private bool _accepted;
        private string _installDir;
        private CheckBox _desktopCb;
        private CheckBox _startCb;
        private CheckBox _runCb;
        private TextBox _folderBox;
        private TextBlock _statusText;
        private TextBlock _detailText;
        private ProgressBar _bar;
        private DispatcherTimer _logTimer;
        private string _currentLog;
        private string _errorText;
        private bool _dark;
        private Button _themeBtn;
        private Button _closeBtn;

        [STAThread]
        public static void Main()
        {
            Application app = new Application();
            app.Run(new InstallerWindow());
        }

        public InstallerWindow()
        {
            Title = "Instalador - OpenTube MP3";
            Width = 940;
            Height = 620;
            MinWidth = 940;
            MinHeight = 620;
            ResizeMode = ResizeMode.NoResize;
            WindowStyle = WindowStyle.None;
            AllowDrop = false;
            AllowsTransparency = true;
            Background = Brushes.Transparent;
            WindowStartupLocation = WindowStartupLocation.CenterScreen;
            FontFamily = new FontFamily("Segoe UI");

            Border shell = new Border();
            shell.CornerRadius = new CornerRadius(16);
            shell.Background = CardBrush;
            shell.BorderBrush = ShellBorder;
            shell.BorderThickness = new Thickness(1);
            shell.Effect = new System.Windows.Media.Effects.DropShadowEffect
            {
                BlurRadius = 26,
                ShadowDepth = 5,
                Opacity = 0.20,
                Color = Colors.Black
            };
            Content = shell;

            Grid root = new Grid();
            root.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(286) });
            root.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            root.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            shell.Child = root;

            UIElement sidebar = BuildSidebar();
            Grid.SetColumn(sidebar, 0);
            root.Children.Add(sidebar);

            System.Windows.Shapes.Rectangle divider = new System.Windows.Shapes.Rectangle
            {
                Fill = DividerBrush,
                Width = 1
            };
            Grid.SetColumn(divider, 1);
            root.Children.Add(divider);

            Grid right = new Grid();
            right.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            right.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
            right.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            Grid.SetColumn(right, 2);
            root.Children.Add(right);

            right.Children.Add(BuildHeader());
            _content = new Grid { Margin = new Thickness(38, 6, 38, 10) };
            Grid.SetRow(_content, 1);
            right.Children.Add(_content);
            right.Children.Add(BuildFooter());

            _installDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "OpenTube MP3");
            if (!Directory.Exists(_installDir))
                _installDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), "OpenTube MP3");

            // Segue o tema do Windows na primeira abertura.
            _dark = SystemUsesDarkMode();
            ApplyTheme();
            SetStep(Step.Welcome);
        }

        // ---------------- layout ----------------
        private UIElement BuildSidebar()
        {
            Grid side = new Grid();
            LinearGradientBrush gradient = new LinearGradientBrush();
            gradient.StartPoint = new Point(0, 0);
            gradient.EndPoint = new Point(1, 1);
            gradient.GradientStops.Add(new GradientStop(Color.FromRgb(17, 26, 51), 0));
            gradient.GradientStops.Add(new GradientStop(Color.FromRgb(59, 47, 181), 1));
            side.Background = gradient;

            StackPanel stack = new StackPanel { Margin = new Thickness(28, 34, 28, 26) };

            Image logo = new Image { Width = 68, Height = 68, HorizontalAlignment = HorizontalAlignment.Left };
            try
            {
                Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("AppIcon.ico");
                if (stream != null)
                {
                    BitmapImage bitmap = new BitmapImage();
                    bitmap.BeginInit();
                    bitmap.StreamSource = stream;
                    bitmap.DecodePixelWidth = 68;
                    bitmap.EndInit();
                    logo.Source = bitmap;
                }
            }
            catch (Exception) { }
            stack.Children.Add(logo);

            stack.Children.Add(Spacer(26));
            stack.Children.Add(Text("OpenTube", 25, Brushes.White, true));
            stack.Children.Add(Text("MP3", 25, Brush("#A5B4FC"), true));
            stack.Children.Add(Spacer(8));
            stack.Children.Add(Text("Áudio e playlists, do seu jeito.", 12, Brush("#C7D2FE")));

            stack.Children.Add(Spacer(34));
            stack.Children.Add(Text("VANTAGENS", 10, Brush("#818CF8"), true));
            stack.Children.Add(Spacer(10));
            stack.Children.Add(Bullet("Alta qualidade", "MP3, M4A, WAV e OGG"));
            stack.Children.Add(Bullet("Gratuito", "Sem anúncios e sem cadastro"));
            stack.Children.Add(Bullet("Simples", "Cole o link e clique em baixar"));
            stack.Children.Add(Bullet("Completo", "Playlists, tags ID3 e temas claro/escuro"));

            Border foot = new Border
            {
                VerticalAlignment = VerticalAlignment.Bottom,
                BorderBrush = Brush("#334155"),
                BorderThickness = new Thickness(0, 1, 0, 0),
                Padding = new Thickness(0, 14, 0, 0)
            };
            foot.Child = Text("Código livre • licença MIT", 10, Brush("#94A3B8"));

            Grid outer = new Grid();
            outer.Children.Add(stack);
            outer.Children.Add(foot);
            side.Children.Add(outer);
            return side;
        }

        private UIElement BuildHeader()
        {
            Grid header = new Grid { Margin = new Thickness(38, 34, 38, 12) };
            header.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            header.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

            StackPanel titles = new StackPanel();
            _title = Text("", 26, TextBrush, true);
            _subtitle = Text("", 12, MutedBrush);
            titles.Children.Add(_title);
            titles.Children.Add(Spacer(6));
            titles.Children.Add(_subtitle);
            header.Children.Add(titles);

            StackPanel actions = new StackPanel
            {
                Orientation = Orientation.Horizontal,
                VerticalAlignment = VerticalAlignment.Center
            };
            _themeBtn = PlainButton(_dark ? "☀" : "☾", 14, MutedBrush);
            _themeBtn.Width = 32;
            _themeBtn.Height = 32;
            _themeBtn.Click += delegate
            {
                _dark = !_dark;
                ApplyTheme();
            };
            actions.Children.Add(_themeBtn);

            _closeBtn = PlainButton("✕", 12, MutedBrush);
            _closeBtn.Width = 30;
            _closeBtn.Height = 30;
            _closeBtn.Click += delegate { Close(); };
            actions.Children.Add(_closeBtn);

            Grid.SetColumn(actions, 1);
            header.Children.Add(actions);
            return header;
        }

        private UIElement BuildFooter()
        {
            Border footer = new Border
            {
                BorderBrush = BorderBrushLight,
                BorderThickness = new Thickness(0, 1, 0, 0),
                Background = CardBrush,
                Padding = new Thickness(38, 0, 38, 0)
            };
            Grid grid = new Grid();
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

            _backBtn = SecondaryButton("Voltar");
            _backBtn.Width = 96;
            Grid.SetColumn(_backBtn, 0);
            grid.Children.Add(_backBtn);

            _cancelBtn = PlainButton("Cancelar", 12, MutedBrush);
            _cancelBtn.Width = 100;
            Grid.SetColumn(_cancelBtn, 2);
            grid.Children.Add(_cancelBtn);

            _nextBtn = PrimaryButton("Avançar");
            _nextBtn.Width = 130;
            Grid.SetColumn(_nextBtn, 3);
            grid.Children.Add(_nextBtn);

            footer.Child = grid;
            return footer;
        }

        private UIElement BuildWelcome()
        {
            StackPanel panel = new StackPanel();
            panel.Children.Add(Text("Tudo pronto para começar", 15, TextBrush, true));
            panel.Children.Add(Spacer(12));
            panel.Children.Add(Text("O OpenTube MP3 será instalado neste computador. O aplicativo e o FFmpeg já vêm incluídos — você não precisa instalar mais nada.",
                13, MutedBrush, false, TextWrapping.Wrap));

            panel.Children.Add(Spacer(22));
            Border box = new Border
            {
                Background = LightBrush,
                BorderBrush = BorderBrushLight,
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(10),
                Padding = new Thickness(20, 18, 20, 18)
            };
            StackPanel features = new StackPanel();
            features.Children.Add(Feature("✓", "Baixe áudio em MP3, M4A, WAV e OGG"));
            features.Children.Add(Feature("✓", "Playlists, tags ID3 e fila de downloads"));
            features.Children.Add(Feature("✓", "Temas claro e escuro, sem anúncios"));
            features.Children.Add(Feature("✓", "Atalhos na área de trabalho e no menu Iniciar"));
            box.Child = features;
            panel.Children.Add(box);

            panel.Children.Add(Spacer(18));
            TextBlock note = Text("Leia os termos de licença antes de instalar.", 11, MutedBrush);
            panel.Children.Add(note);
            return panel;
        }

        private UIElement BuildLicense()
        {
            StackPanel panel = new StackPanel();
            panel.Children.Add(Text("Licença de uso", 15, TextBrush, true));
            panel.Children.Add(Spacer(10));
            panel.Children.Add(Text("O código do OpenTube MP3 é livre (MIT). As dependências usadas têm suas próprias licenças.",
                12, MutedBrush, false, TextWrapping.Wrap));
            panel.Children.Add(Spacer(12));

            Border box = new Border
            {
                Background = LightBrush,
                BorderBrush = BorderBrushLight,
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(8),
                Height = 250
            };
            TextBlock license = Text(ReadResource(LicenseResource), 11, TextBrush, false, TextWrapping.Wrap);
            license.Margin = new Thickness(14);
            ScrollViewer scroll = new ScrollViewer { Content = license, VerticalScrollBarVisibility = ScrollBarVisibility.Auto };
            box.Child = scroll;
            panel.Children.Add(box);

            CheckBox cb = new CheckBox
            {
                Content = "Li e aceito os termos de licença",
                FontSize = 12,
                Foreground = TextBrush,
                Margin = new Thickness(0, 16, 0, 0)
            };
            cb.Checked += delegate { _accepted = true; RefreshButtons(); };
            cb.Unchecked += delegate { _accepted = false; RefreshButtons(); };
            panel.Children.Add(cb);
            return panel;
        }

        private UIElement BuildOptions()
        {
            StackPanel panel = new StackPanel();
            panel.Children.Add(Text("Escolha onde instalar", 15, TextBrush, true));
            panel.Children.Add(Spacer(16));

            panel.Children.Add(Text("Pasta de instalação", 11, MutedBrush, true));
            Grid folder = new Grid();
            folder.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            folder.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            _folderBox = new TextBox
            {
                Text = _installDir,
                FontSize = 12,
                Height = 36,
                Padding = new Thickness(10, 7, 10, 7),
                Background = CardBrush,
                BorderBrush = BorderBrushLight,
                Foreground = TextBrush,
                VerticalContentAlignment = VerticalAlignment.Center
            };
            _folderBox.TextChanged += delegate { _installDir = _folderBox.Text.Trim(); };
            folder.Children.Add(_folderBox);
            Button browse = SecondaryButton("Procurar...");
            browse.Width = 104;
            browse.Height = 36;
            browse.Margin = new Thickness(10, 0, 0, 0);
            browse.Click += delegate
            {
                using (WinForms.FolderBrowserDialog dialog = new WinForms.FolderBrowserDialog())
                {
                    dialog.Description = "Escolha a pasta de instalação";
                    dialog.ShowNewFolderButton = true;
                    if (!string.IsNullOrEmpty(_folderBox.Text)) dialog.SelectedPath = _folderBox.Text;
                    if (dialog.ShowDialog() == WinForms.DialogResult.OK) _folderBox.Text = dialog.SelectedPath;
                }
            };
            Grid.SetColumn(browse, 1);
            folder.Children.Add(browse);
            panel.Children.Add(folder);

            panel.Children.Add(Spacer(22));
            panel.Children.Add(Text("Atalhos", 11, MutedBrush, true));
            _desktopCb = Option("Criar atalho na área de trabalho");
            _startCb = Option("Criar atalho no menu Iniciar");
            panel.Children.Add(_desktopCb);
            panel.Children.Add(_startCb);

            panel.Children.Add(Spacer(18));
            _runCb = Option("Executar o OpenTube MP3 ao terminar");
            panel.Children.Add(_runCb);

            panel.Children.Add(Spacer(20));
            panel.Children.Add(Text("Será instalado para todos os usuários deste computador.", 11, MutedBrush));
            return panel;
        }

        private UIElement BuildProgress()
        {
            StackPanel panel = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
            _statusText = Text("Preparando instalação...", 17, TextBrush, true);
            panel.Children.Add(_statusText);
            panel.Children.Add(Spacer(10));
            panel.Children.Add(Text(_uninstallMode
                    ? "Removendo o OpenTube MP3 deste computador."
                    : "Copiando arquivos e criando atalhos. Isso pode levar alguns instantes.",
                12, MutedBrush, false, TextWrapping.Wrap));
            panel.Children.Add(Spacer(26));

            _bar = new ProgressBar
            {
                Height = 8,
                IsIndeterminate = true,
                Foreground = Accent,
                Background = Brush("#EDEFF5")
            };
            panel.Children.Add(_bar);
            panel.Children.Add(Spacer(14));
            _detailText = Text("", 11, MutedBrush, false, TextWrapping.Wrap);
            panel.Children.Add(_detailText);
            return panel;
        }

        private UIElement BuildFinish()
        {
            StackPanel panel = new StackPanel { VerticalAlignment = VerticalAlignment.Center,
                                                HorizontalAlignment = HorizontalAlignment.Left };
            Border circle = new Border
            {
                Width = 62, Height = 62, CornerRadius = new CornerRadius(31),
                Background = Brush("#DCFCE7"), HorizontalAlignment = HorizontalAlignment.Left
            };
            TextBlock check = Text("✓", 34, SuccessBrush, true);
            check.HorizontalAlignment = HorizontalAlignment.Center;
            check.VerticalAlignment = VerticalAlignment.Center;
            circle.Child = check;
            panel.Children.Add(circle);

            panel.Children.Add(Spacer(22));
            panel.Children.Add(Text(_uninstallMode ? "Desinstalação concluída!" : "Instalação concluída!",
                22, TextBrush, true));
            panel.Children.Add(Spacer(10));
            panel.Children.Add(Text(_uninstallMode
                    ? "O OpenTube MP3 foi removido deste computador."
                    : "O OpenTube MP3 está pronto para usar. Cole um link e comece a baixar áudio!",
                13, MutedBrush, false, TextWrapping.Wrap));
            panel.Children.Add(Spacer(24));
            panel.Children.Add(Text("Obrigado por usar software livre. ♥", 12, Accent));
            return panel;
        }

        private UIElement BuildError()
        {
            StackPanel panel = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
            panel.Children.Add(Text("Não foi possível concluir", 22, ErrorBrush, true));
            panel.Children.Add(Spacer(12));
            panel.Children.Add(Text(_errorText, 13, TextBrush, false, TextWrapping.Wrap));
            panel.Children.Add(Spacer(14));
            panel.Children.Add(Text("Log: " + _currentLog, 11, MutedBrush, false, TextWrapping.Wrap));
            return panel;
        }

        // ---------------- navegacao ----------------
        private void SetStep(Step step)
        {
            _step = step;
            // Nao deixa fechar a janela enquanto o msiexec esta rodando.
            if (_closeBtn != null) _closeBtn.IsEnabled = (step != Step.Progress);
            _content.Children.Clear();

            if (step == Step.Welcome)
            {
                SetHeader("Bem-vindo ao OpenTube MP3", "Instalador versão 1.1.2 • 64 bits");
                _content.Children.Add(BuildWelcome());
            }
            else if (step == Step.License)
            {
                SetHeader("Termos de licença", "Leia antes de continuar");
                _content.Children.Add(BuildLicense());
            }
            else if (step == Step.Options)
            {
                SetHeader("Opções de instalação", "Personalize a instalação");
                _content.Children.Add(BuildOptions());
            }
            else if (step == Step.Progress)
            {
                SetHeader(_uninstallMode ? "Desinstalando" : "Instalando", "Aguarde...");
                _content.Children.Add(BuildProgress());
                StartMsiProcess();
            }
            else if (step == Step.Finish)
            {
                SetHeader("Concluído", "Tudo pronto");
                _content.Children.Add(BuildFinish());
                if (!_uninstallMode && _runCb != null && _runCb.IsChecked == true)
                {
                    try
                    {
                        string exe = Path.Combine(_installDir, AppExe);
                        if (File.Exists(exe)) Process.Start(exe);
                    }
                    catch (Exception) { }
                }
            }
            else
            {
                SetHeader("Erro na instalação", "Verifique o log para detalhes");
                _content.Children.Add(BuildError());
            }
            RefreshButtons();
        }

        private void SetHeader(string title, string subtitle)
        {
            _title.Text = title;
            _subtitle.Text = subtitle;
        }

        private void RefreshButtons()
        {
            bool busy = _step == Step.Progress;
            _backBtn.Visibility = (_step == Step.License || _step == Step.Options) ? Visibility.Visible : Visibility.Hidden;
            _cancelBtn.Visibility = busy ? Visibility.Hidden : Visibility.Visible;
            _nextBtn.IsEnabled = !busy;

            if (_step == Step.Welcome)
            {
                bool installed = IsInstalled();
                _nextBtn.Content = "Instalar";
                _cancelBtn.Content = installed ? "Desinstalar" : "Sair";
            }
            else if (_step == Step.License)
            {
                _nextBtn.Content = "Avançar";
                _nextBtn.IsEnabled = _accepted;
                _cancelBtn.Content = "Sair";
            }
            else if (_step == Step.Options)
            {
                _nextBtn.Content = "Instalar";
                _cancelBtn.Content = "Sair";
            }
            else if (_step == Step.Finish || _step == Step.Error)
            {
                _nextBtn.Content = "Fechar";
                _cancelBtn.Visibility = Visibility.Hidden;
            }
        }

        private void Next()
        {
            if (_step == Step.Welcome) SetStep(Step.License);
            else if (_step == Step.License) SetStep(Step.Options);
            else if (_step == Step.Options) SetStep(Step.Progress);
            else Close();
        }

        private void Back()
        {
            if (_step == Step.License) SetStep(Step.Welcome);
            else if (_step == Step.Options) SetStep(Step.License);
        }

        private void SecondaryAction()
        {
            if (_step == Step.Welcome)
            {
                if (IsInstalled())
                {
                    _uninstallMode = true;
                    SetStep(Step.Progress);
                }
                else Close();
            }
            else Close();
        }

        // ---------------- MSI ----------------
        [DllImport("msi.dll", EntryPoint = "MsiEnumRelatedProductsW",
                   CharSet = CharSet.Unicode, ExactSpelling = true)]
        // BOOL = UINT: MsiEnumRelatedProducts(upgradeCode, reservado, indice, buffer).
        private static extern uint MsiEnumRelatedProducts(
            string upgradeCode, uint reservado, uint indice, StringBuilder productCode);

        // Retorna o ProductCode realmente registrado para o UpgradeCode deste produto.
        private static string FindInstalledProduct()
        {
            try
            {
                StringBuilder buffer = new StringBuilder(64);
                for (uint index = 0; index < 16; index++)
                {
                    if (MsiEnumRelatedProducts(UpgradeCode, 0, index, buffer) != 0) break;
                    string found = buffer.ToString();
                    if (!string.IsNullOrEmpty(found)) return found;
                }
            }
            catch (Exception) { }
            return null;
        }

        private static string UninstallProductCode()
        {
            string found = FindInstalledProduct();
            return string.IsNullOrEmpty(found) ? ProductCode : found;
        }

        private static bool IsInstalled()
        {
            if (FindInstalledProduct() != null) return true;

            string[] keys = new string[]
            {
                "SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\" + ProductCode,
                "SOFTWARE\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\" + ProductCode
            };
            RegistryView[] views = new RegistryView[] { RegistryView.Registry64, RegistryView.Registry32 };
            foreach (RegistryView view in views)
            {
                foreach (string key in keys)
                {
                    try
                    {
                        using (RegistryKey baseKey = RegistryKey.OpenBaseKey(RegistryHive.LocalMachine, view))
                        using (RegistryKey sub = baseKey.OpenSubKey(key))
                        {
                            if (sub != null) return true;
                        }
                    }
                    catch (Exception) { }
                }
            }
            // Fallback para o caso de uma instalacao antiga sem registro de UpgradeCode.
            string[] folders = new string[]
            {
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "OpenTube MP3", AppExe),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), "OpenTube MP3", AppExe)
            };
            foreach (string folder in folders)
            {
                if (File.Exists(folder)) return true;
            }
            return false;
        }

        private void StartMsiProcess()
        {
            _currentLog = Path.Combine(Path.GetTempPath(), "OpenTubeMP3Setup");
            try
            {
                Directory.CreateDirectory(_currentLog);
                string msiPath = Path.Combine(_currentLog, "OpenTubeMP3.msi");
                using (Stream source = Assembly.GetExecutingAssembly().GetManifestResourceStream(MsiResource))
                {
                    if (source == null) throw new FileNotFoundException("MSI incorporado não encontrado.");
                    using (FileStream target = File.Create(msiPath)) source.CopyTo(target);
                }

                string log = Path.Combine(_currentLog, _uninstallMode ? "uninstall.log" : "install.log");
                if (File.Exists(log)) File.Delete(log);

                string args;
                if (_uninstallMode)
                {
                    // Usa o ProductCode registrado (pode mudar entre versoes com MajorUpgrade).
                    args = "/x \"" + UninstallProductCode() + "\" /qn /norestart /L* \"" + log + "\"";
                }
                else
                {
                    args = "/i \"" + msiPath + "\" /qn /norestart /L* \"" + log + "\" " +
                           "INSTALLFOLDER=\"" + _installDir + "\" " +
                           "CREATE_DESKTOP_SHORTCUT=" + (_desktopCb.IsChecked == true ? "1" : "0") + " " +
                           "CREATE_STARTMENU_SHORTCUT=" + (_startCb.IsChecked == true ? "1" : "0");
                }

                string msiexec = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), "msiexec.exe");
                if (!File.Exists(msiexec)) msiexec = "msiexec.exe";
                ProcessStartInfo psi = new ProcessStartInfo(msiexec, args);
                psi.UseShellExecute = false;
                psi.CreateNoWindow = true;
                _logTimer = new DispatcherTimer();
                _logTimer.Interval = TimeSpan.FromMilliseconds(350);
                _logTimer.Tick += delegate { UpdateFromLog(log); };
                _logTimer.Start();

                Task.Factory.StartNew(delegate
                {
                    int code = -1;
                    string failure = null;
                    try
                    {
                        using (Process process = Process.Start(psi))
                        {
                            process.WaitForExit();
                            code = process.ExitCode;
                        }
                    }
                    catch (Exception ex)
                    {
                        code = -99;
                        failure = ex.Message;
                    }
                    int result = code;
                    Dispatcher.Invoke(new Action(delegate
                    {
                        if (_logTimer != null) _logTimer.Stop();
                        if (result == 0 || result == 3010)
                            SetStep(Step.Finish);
                        else
                        {
                            if (string.IsNullOrEmpty(failure))
                                failure = "O Windows Installer retornou o código " + result.ToString(CultureInfo.InvariantCulture) + ".";
                            _errorText = failure;
                            SetStep(Step.Error);
                        }
                    }));
                });
            }
            catch (Exception ex)
            {
                _errorText = ex.Message;
                SetStep(Step.Error);
            }
        }

        private void UpdateFromLog(string log)
        {
            try
            {
                if (!File.Exists(log) || _statusText == null) return;
                using (FileStream stream = new FileStream(log, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
                using (StreamReader reader = new StreamReader(stream))
                {
                    string line;
                    string last = "";
                    while ((line = reader.ReadLine()) != null)
                    {
                        if (line.IndexOf("Action start", StringComparison.OrdinalIgnoreCase) >= 0) last = line;
                    }
                    if (!string.IsNullOrEmpty(last))
                    {
                        string lower = last.ToLowerInvariant();
                        if (lower.Contains("installfiles")) _statusText.Text = "Copiando arquivos...";
                        else if (lower.Contains("createshortcuts")) _statusText.Text = "Criando atalhos...";
                        else if (lower.Contains("installfinalize")) _statusText.Text = "Finalizando...";
                        else if (lower.Contains("publishproduct")) _statusText.Text = "Registrando o produto...";
                        else if (lower.Contains("removefiles")) _statusText.Text = "Removendo arquivos...";
                        else if (lower.Contains("installinitialize")) _statusText.Text = "Preparando...";
                        _detailText.Text = Shorten(last, 120);
                    }
                }
            }
            catch (Exception) { }
        }

        // ---------------- tema ----------------
        private void ApplyTheme()
        {
            Accent.Color = ColorOf(_dark ? "#6D6DE0" : "#5B5BD6");
            AccentDark.Color = ColorOf(_dark ? "#5B5BD6" : "#4F46E5");
            TextBrush.Color = ColorOf(_dark ? "#E2E8F0" : "#1F2937");
            MutedBrush.Color = ColorOf(_dark ? "#94A3B8" : "#6B7280");
            BorderBrushLight.Color = ColorOf(_dark ? "#334155" : "#E5E7EB");
            LightBrush.Color = ColorOf(_dark ? "#172033" : "#F8FAFC");
            CardBrush.Color = ColorOf(_dark ? "#1E293B" : "#FFFFFF");
            ShellBorder.Color = ColorOf(_dark ? "#334155" : "#D6DCE8");
            DividerBrush.Color = ColorOf(_dark ? "#334155" : "#EEF1F6");
            SuccessBrush.Color = ColorOf(_dark ? "#4ADE80" : "#16A34A");
            ErrorBrush.Color = ColorOf(_dark ? "#F87171" : "#DC2626");
            if (_themeBtn != null) _themeBtn.Content = _dark ? "☀" : "☾";
        }

        private static bool SystemUsesDarkMode()
        {
            try
            {
                using (RegistryKey key = Registry.CurrentUser.OpenSubKey(
                    "Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize"))
                {
                    if (key != null)
                    {
                        object value = key.GetValue("AppsUseLightTheme");
                        if (value is int) return ((int)value) == 0;
                    }
                }
            }
            catch (Exception) { }
            return false;
        }

        private static Color ColorOf(string hex)
        {
            return ((SolidColorBrush)new BrushConverter().ConvertFromString(hex)).Color;
        }

        private static Binding Templated(string property)
        {
            return new Binding(property)
            {
                RelativeSource = new RelativeSource(RelativeSourceMode.TemplatedParent)
            };
        }

        // ---------------- helpers ----------------
        private void Wire()
        {
            _backBtn.Click += delegate { Back(); };
            _nextBtn.Click += delegate { Next(); };
            _cancelBtn.Click += delegate { SecondaryAction(); };
        }

        protected override void OnSourceInitialized(EventArgs e)
        {
            base.OnSourceInitialized(e);
            Wire();
        }

        protected override void OnClosing(CancelEventArgs e)
        {
            if (_step == Step.Progress) e.Cancel = true;
            base.OnClosing(e);
        }

        private static TextBlock Text(string value, double size, Brush color)
        {
            return Text(value, size, color, false, TextWrapping.NoWrap);
        }

        private static TextBlock Text(string value, double size, Brush color, bool bold,
                                      TextWrapping wrap = TextWrapping.NoWrap)
        {
            return new TextBlock
            {
                Text = value,
                FontSize = size,
                Foreground = color,
                FontWeight = bold ? FontWeights.Bold : FontWeights.Normal,
                TextWrapping = wrap,
                LineHeight = size * 1.45
            };
        }

        private static TextBlock Text(string value, double size, Brush color, bool bold)
        {
            return Text(value, size, color, bold, TextWrapping.NoWrap);
        }

        private static StackPanel Spacer(double height)
        {
            return new StackPanel { Height = height };
        }

        private static StackPanel Bullet(string title, string detail)
        {
            StackPanel panel = new StackPanel { Margin = new Thickness(0, 0, 0, 14) };
            panel.Children.Add(Text(title, 12, Brushes.White, true));
            panel.Children.Add(Text(detail, 10, Brush("#A5B4FC")));
            return panel;
        }

        private static StackPanel Feature(string mark, string text)
        {
            StackPanel row = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 0, 0, 10) };
            row.Children.Add(Text(mark, 13, SuccessBrush, true));
            row.Children.Add(Text("  " + text, 12, TextBrush));
            return row;
        }

        private static CheckBox Option(string label)
        {
            return new CheckBox
            {
                Content = label,
                IsChecked = true,
                FontSize = 12,
                Foreground = TextBrush,
                Margin = new Thickness(0, 6, 0, 0)
            };
        }

        private static Button PrimaryButton(string label)
        {
            Button button = new Button
            {
                Content = label,
                FontSize = 12,
                FontWeight = FontWeights.SemiBold,
                Foreground = Brushes.White,
                Background = Accent,
                BorderThickness = new Thickness(0),
                Height = 40,
                Cursor = Cursors.Hand,
                Margin = new Thickness(10, 18, 0, 18)
            };
            ApplyRoundTemplate(button, Brush("#22000000"));
            return button;
        }

        private static Button SecondaryButton(string label)
        {
            Button button = new Button
            {
                Content = label,
                FontSize = 12,
                Foreground = TextBrush,
                Background = CardBrush,
                BorderBrush = BorderBrushLight,
                BorderThickness = new Thickness(1),
                Height = 40,
                Cursor = Cursors.Hand,
                Margin = new Thickness(10, 18, 0, 18)
            };
            ApplyRoundTemplate(button, Brush("#12000000"));
            return button;
        }

        private static Button PlainButton(string label, double size, Brush color)
        {
            Button button = new Button
            {
                Content = label,
                FontSize = size,
                Foreground = color,
                Background = Brushes.Transparent,
                BorderThickness = new Thickness(0),
                Cursor = Cursors.Hand,
                VerticalAlignment = VerticalAlignment.Center
            };
            return button;
        }

        private static void ApplyRoundTemplate(Button button, Brush hover)
        {
            ControlTemplate template = new ControlTemplate(typeof(Button));
            FrameworkElementFactory border = new FrameworkElementFactory(typeof(Border));
            border.SetValue(Border.CornerRadiusProperty, new CornerRadius(8));
            border.SetValue(Border.PaddingProperty, new Thickness(12, 8, 12, 8));
            // TemplateBinding mantem a cor sincronizada quando o tema muda.
            border.SetBinding(Border.BackgroundProperty, Templated("Background"));
            border.SetBinding(Border.BorderBrushProperty, Templated("BorderBrush"));
            border.SetBinding(Border.BorderThicknessProperty, Templated("BorderThickness"));
            FrameworkElementFactory presenter = new FrameworkElementFactory(typeof(ContentPresenter));
            presenter.SetValue(ContentPresenter.HorizontalAlignmentProperty, HorizontalAlignment.Center);
            presenter.SetValue(ContentPresenter.VerticalAlignmentProperty, VerticalAlignment.Center);
            border.AppendChild(presenter);
            template.VisualTree = border;
            Trigger trigger = new Trigger { Property = Button.IsMouseOverProperty, Value = true };
            trigger.Setters.Add(new Setter(Border.BackgroundProperty, hover));
            template.Triggers.Add(trigger);
            button.Template = template;
        }

        private static SolidColorBrush Brush(string hex)
        {
            // new SolidColorBrush nao fica congelado: permite trocar a cor depois.
            return new SolidColorBrush(ColorOf(hex));
        }

        private static string Shorten(string text, int max)
        {
            text = text.Trim();
            return text.Length <= max ? text : text.Substring(0, max) + "...";
        }

        private static string ReadResource(string name)
        {
            using (Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(name))
            {
                if (stream == null) return "Licença MIT — Copyright (c) 2026 OpenTube MP3 contributors.";
                using (StreamReader reader = new StreamReader(stream)) return reader.ReadToEnd();
            }
        }
    }
}
