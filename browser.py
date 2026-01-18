import sys
import os
import json
import platform  # Added for better OS detection
from urllib.parse import urlparse

# --- IMPORTS ---
try:
    import keyring
except ImportError:
    print("Warning: 'keyring' not found. Passwords will not save correctly.")
    keyring = None

from PyQt6.QtCore import QUrl, Qt, QSize
from PyQt6.QtWidgets import (QApplication, QMainWindow, QToolBar, QLineEdit, 
                             QTabWidget, QWidget, QDialog, QComboBox, 
                             QPushButton, QFormLayout, QToolButton, QFileDialog,
                             QDockWidget, QListWidget, QListWidgetItem, QMenu,
                             QMessageBox, QStatusBar, QLabel, QInputDialog, QStyle,
                             QVBoxLayout, QHBoxLayout)
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWebEngineCore import QWebEngineUrlRequestInterceptor, QWebEngineProfile, QWebEnginePage
from PyQt6.QtWebEngineWidgets import QWebEngineView

# --- MODERN STYLE ---
CTK_STYLE = """
    QMainWindow { background-color: #242424; }
    QWidget { background-color: #242424; color: #DCE4EE; font-family: "Segoe UI", Roboto, sans-serif; font-size: 14px; }
    
    /* Toolbar area */
    QToolBar { background-color: #2B2B2B; border-bottom: 2px solid #1F1F1F; spacing: 8px; padding: 5px; }
    QToolButton { background-color: transparent; border-radius: 6px; padding: 6px; }
    QToolButton:hover { background-color: #3A3A3A; }
    QToolButton:pressed { background-color: #1F538D; }
    
    /* URL Bar */
    QLineEdit { 
        background-color: #343638; 
        color: #FFFFFF; 
        border: 2px solid #3E454A; 
        border-radius: 6px; 
        padding: 6px 12px; 
    }
    QLineEdit:focus { border: 2px solid #1F538D; }

    /* Tabs */
    QTabWidget::pane { border: 0px solid #2B2B2B; background: #242424; }
    QTabBar::tab { 
        background: #2B2B2B; 
        color: #A0A0A0; 
        padding: 8px 20px; 
        margin-right: 2px;
        border-top-left-radius: 6px;
        border-top-right-radius: 6px;
        min-width: 120px;
    }
    QTabBar::tab:selected { background: #1F538D; color: white; }
    QTabBar::tab:hover:!selected { background: #3A3A3A; }
    
    /* Dialogs */
    QDialog { background-color: #242424; }
    QLabel { color: #DCE4EE; font-weight: bold; }
    
    /* Standard Buttons */
    QPushButton { 
        background-color: #1F538D; 
        color: white; 
        border-radius: 6px; 
        padding: 8px 16px; 
        font-weight: bold;
        border: none;
    }
    QPushButton:hover { background-color: #1A4678; }
    QPushButton:pressed { background-color: #14375E; }
    
    /* ComboBox */
    QComboBox { background-color: #343638; border-radius: 6px; padding: 5px; border: 1px solid #3E454A; }
    QComboBox::drop-down { border: none; }

    /* Sidebar/Dock */
    QDockWidget { titlebar-close-icon: url(close.png); titlebar-normal-icon: url(undock.png); }
    QDockWidget::title { background: #2B2B2B; text-align: center; padding: 5px; }
    QListWidget { background-color: #2B2B2B; border: none; outline: none; }
    QListWidget::item { padding: 8px; border-radius: 4px; color: #DCE4EE; }
    QListWidget::item:selected { background-color: #1F538D; }
    QListWidget::item:hover { background-color: #3A3A3A; }
    
    /* Menus */
    QMenu { background-color: #2B2B2B; border: 1px solid #1F1F1F; }
    QMenu::item { padding: 6px 24px; color: #DCE4EE; }
    QMenu::item:selected { background-color: #1F538D; }
"""

HOME_PAGE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body { background-color: #242424; color: white; font-family: 'Segoe UI', sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
        .container { text-align: center; padding: 40px; border-radius: 20px; background-color: #2B2B2B; box-shadow: 0 4px 15px rgba(0,0,0,0.3); }
        h1 { font-size: 3em; margin-bottom: 0.2em; color: #1F538D; }
        p { font-size: 1.2em; color: #A0A0A0; }
    </style>
</head>
<body>
    <div class="container">
        <h1>YoshBrows</h1>
        <p>Modern. Secure. Yours.</p>
    </div>
</body>
</html>
"""

# --- SECURE PASSWORD MANAGER ---
class PasswordManager:
    def __init__(self, base_path):
        self.pass_file = os.path.join(base_path, "passwords.json")
        self.passwords = self.load_passwords()
        self.service_name = "YoshBrows_Secure_Store"

    def load_passwords(self):
        if not os.path.exists(self.pass_file): return {}
        try:
            with open(self.pass_file, "r") as f: return json.load(f)
        except: return {}

    def save_credentials(self, domain, username, password):
        self.passwords[domain] = username
        with open(self.pass_file, "w") as f: json.dump(self.passwords, f)
        if keyring:
            try:
                keyring_account = f"{domain}|{username}"
                keyring.set_password(self.service_name, keyring_account, password)
            except Exception as e:
                print(f"Keyring Error: {e}")

    def get_credentials(self, domain):
        if domain in self.passwords:
            username = self.passwords[domain]
            if keyring:
                try:
                    keyring_account = f"{domain}|{username}"
                    password = keyring.get_password(self.service_name, keyring_account)
                    return username, password
                except:
                    return username, None
        return None, None

# --- AD-BLOCKER ---
class RequestInterceptor(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, info):
        url = info.requestUrl().toString()
        block_list = ["doubleclick.net", "google-analytics.com", "facebook.com/tr/", "ads.google"]
        for block in block_list:
            if block in url:
                info.block(True)
                return

# --- DIALOGS ---
class BookmarkDialog(QDialog):
    def __init__(self, parent=None, title="", url=""):
        super().__init__(parent)
        self.setWindowTitle("Edit Bookmark")
        self.resize(400, 150)
        self.layout = QFormLayout(self)
        
        self.title_input = QLineEdit(title)
        self.url_input = QLineEdit(url)
        
        self.layout.addRow("Title:", self.title_input)
        self.layout.addRow("URL:", self.url_input)
        
        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self.accept)
        self.layout.addRow(self.save_btn)

    def get_data(self):
        return self.title_input.text(), self.url_input.text()

class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.resize(350, 200)
        self.layout = QFormLayout(self)
        
        self.search_engine_combo = QComboBox()
        self.search_engine_combo.addItems(["Google", "DuckDuckGo", "Bing"])
        idx = self.search_engine_combo.findText(parent.current_search_engine)
        if idx >= 0: self.search_engine_combo.setCurrentIndex(idx)
        
        self.tab_pos_combo = QComboBox()
        self.tab_pos_combo.addItems(["Top", "Left", "Right", "Bottom"])
        self.tab_pos_combo.setCurrentIndex(self.tab_pos_combo.findText(parent.current_tab_position))

        self.layout.addRow("Search Engine:", self.search_engine_combo)
        self.layout.addRow("Tab Position:", self.tab_pos_combo)

        # About Section
        about_btn = QPushButton("About YoshBrows")
        about_btn.clicked.connect(lambda: QMessageBox.information(self, "About", f"YoshBrows v1.0\n\nUser Agent:\n{parent.user_agent}"))
        self.layout.addRow(about_btn)

        self.save_btn = QPushButton("Save & Apply")
        self.save_btn.clicked.connect(self.apply_settings)
        self.layout.addRow(self.save_btn)
        self.parent_window = parent

    def apply_settings(self):
        self.parent_window.current_search_engine = self.search_engine_combo.currentText()
        self.parent_window.current_tab_position = self.tab_pos_combo.currentText()
        self.parent_window.apply_visual_settings()
        self.parent_window.save_app_settings() 
        self.accept()

class LoginDialog(QDialog):
    def __init__(self, domain, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Save Login for {domain}")
        self.resize(350, 180)
        self.layout = QFormLayout(self)
        
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("Username")
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("Password")
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        
        self.layout.addRow("Username:", self.user_input)
        self.layout.addRow("Password:", self.pass_input)
        
        self.save_btn = QPushButton("Save Credentials")
        self.save_btn.clicked.connect(self.accept)
        self.layout.addRow(self.save_btn)

    def get_data(self):
        return self.user_input.text(), self.pass_input.text()

# --- MAIN WINDOW ---
class MainWindow(QMainWindow):
    def __init__(self):
        super(MainWindow, self).__init__()
        self.setWindowTitle("YoshBrows")
        self.resize(1200, 800)
        
        # Paths
        self.base_path = os.path.join(os.path.expanduser("~"), ".yoshbrows_data")
        if not os.path.exists(self.base_path): os.makedirs(self.base_path)
        self.bookmarks_path = os.path.join(self.base_path, "bookmarks.json")
        self.settings_path = os.path.join(self.base_path, "settings.json")

        # Managers
        self.pwd_manager = PasswordManager(self.base_path)

        # --- PROFILE & USER AGENT SETUP ---
        self.profile = QWebEngineProfile("YoshBrowsProfile", self)
        self.profile.setPersistentStoragePath(self.base_path)
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
        
        # ROBUST OS DETECTION
        os_name = platform.system()
        ua_os = "X11; Linux x86_64" # Default
        
        if os_name == "Windows":
            ua_os = "Windows NT 10.0; Win64; x64"
        elif os_name == "Darwin":
            ua_os = "Macintosh; Intel Mac OS X 10_15_7"
        
        # Modern Chrome User Agent (v124) with YoshBrows tag
        self.user_agent = f"Mozilla/5.0 ({ua_os}) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 YoshBrows/1.0"
        self.profile.setHttpUserAgent(self.user_agent)

        self.interceptor = RequestInterceptor()
        self.profile.setUrlRequestInterceptor(self.interceptor)
        self.profile.downloadRequested.connect(self.handle_download_request)

        # Config
        self.current_search_engine = "Google"
        self.current_tab_position = "Top"
        self.load_app_settings()

        # Home Page
        self.home_file_path = os.path.abspath("home.html")
        with open(self.home_file_path, "w") as f: f.write(HOME_PAGE_HTML)
        self.home_url = QUrl.fromLocalFile(self.home_file_path)

        # Apply Style
        self.setStyleSheet(CTK_STYLE)

        # --- UI ---
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_current_tab)
        self.tabs.currentChanged.connect(self.current_tab_changed)
        self.tabs.tabBarDoubleClicked.connect(lambda i: self.add_new_tab())
        
        self.new_tab_btn = QToolButton()
        self.new_tab_btn.setIcon(self.get_icon("list-add", QStyle.StandardPixmap.SP_FileIcon))
        self.new_tab_btn.clicked.connect(lambda: self.add_new_tab())
        self.tabs.setCornerWidget(self.new_tab_btn, Qt.Corner.TopRightCorner)
        self.setCentralWidget(self.tabs)

        # Toolbar
        navbar = QToolBar()
        navbar.setMovable(False)
        self.addToolBar(navbar)

        # Nav
        navbar.addAction(self.create_action("go-previous", QStyle.StandardPixmap.SP_ArrowBack, "Back", lambda: self.tabs.currentWidget().back()))
        navbar.addAction(self.create_action("go-next", QStyle.StandardPixmap.SP_ArrowForward, "Forward", lambda: self.tabs.currentWidget().forward()))
        navbar.addAction(self.create_action("view-refresh", QStyle.StandardPixmap.SP_BrowserReload, "Reload", lambda: self.tabs.currentWidget().reload()))
        navbar.addAction(self.create_action("go-home", QStyle.StandardPixmap.SP_DirHomeIcon, "Home", lambda: self.tabs.currentWidget().setUrl(self.home_url)))

        self.url_bar = QLineEdit()
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        navbar.addWidget(self.url_bar)

        # Password
        self.pwd_btn = QToolButton()
        self.pwd_btn.setIcon(self.get_icon("dialog-password", QStyle.StandardPixmap.SP_DriveNetIcon))
        self.pwd_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.pwd_btn.clicked.connect(self.show_password_menu)
        navbar.addWidget(self.pwd_btn)

        # Sidebar Toggle
        navbar.addAction(self.create_action("view-list-details", QStyle.StandardPixmap.SP_FileDialogDetailedView, "Bookmarks", self.toggle_bookmarks_dock))
        
        # Settings
        navbar.addAction(self.create_action("preferences-system", QStyle.StandardPixmap.SP_ComputerIcon, "Settings", self.open_settings))

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        self.create_bookmarks_dock()
        self.apply_visual_settings()
        self.add_new_tab(self.home_url, 'Home')

    def create_action(self, theme, fallback, tooltip, func):
        action = QAction(self.get_icon(theme, fallback), tooltip, self)
        action.triggered.connect(func)
        return action

    def get_icon(self, theme_name, fallback_enum):
        icon = QIcon.fromTheme(theme_name)
        if icon.isNull(): return self.style().standardIcon(fallback_enum)
        return icon

    # --- TAB LOGIC ---
    def close_current_tab(self, i):
        if self.tabs.count() < 2: 
            return 
        widget = self.tabs.widget(i)
        self.tabs.removeTab(i)
        widget.deleteLater()
        widget = None

    def add_new_tab(self, qurl=None, label="New Tab"):
        if qurl is None: qurl = self.home_url
        browser = QWebEngineView()
        browser.setPage(QWebEnginePage(self.profile, browser))
        browser.setUrl(qurl)
        browser.urlChanged.connect(lambda q, b=browser: self.update_url_bar(q, b))
        browser.titleChanged.connect(lambda t, b=browser: self.update_tab_title(b, t))
        i = self.tabs.addTab(browser, label)
        self.tabs.setCurrentIndex(i)

    # --- BOOKMARK MANAGEMENT ---
    def create_bookmarks_dock(self):
        self.bookmarks_dock = QDockWidget("Bookmarks", self)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0,0,0,0)
        
        self.bookmarks_list = QListWidget()
        self.bookmarks_list.itemDoubleClicked.connect(self.load_bookmark)
        self.bookmarks_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.bookmarks_list.customContextMenuRequested.connect(self.show_bookmark_context_menu)
        layout.addWidget(self.bookmarks_list)
        
        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Add")
        add_btn.clicked.connect(self.manual_add_bookmark)
        del_btn = QPushButton("Delete")
        del_btn.clicked.connect(self.delete_selected_bookmark)
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(del_btn)
        layout.addLayout(btn_layout)
        
        self.bookmarks_dock.setWidget(container)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.bookmarks_dock)
        self.load_bookmarks_from_file()
        self.bookmarks_dock.hide()

    def show_bookmark_context_menu(self, pos):
        item = self.bookmarks_list.itemAt(pos)
        menu = QMenu(self)
        
        add_action = QAction("Add New Bookmark", self)
        add_action.triggered.connect(self.manual_add_bookmark)
        menu.addAction(add_action)

        if item:
            menu.addSeparator()
            edit_action = QAction("Edit", self)
            edit_action.triggered.connect(lambda: self.edit_bookmark(item))
            menu.addAction(edit_action)
            
            del_action = QAction("Delete", self)
            del_action.triggered.connect(lambda: self.delete_selected_bookmark())
            menu.addAction(del_action)

        menu.exec(self.bookmarks_list.mapToGlobal(pos))

    def manual_add_bookmark(self):
        curr = self.tabs.currentWidget()
        default_title = curr.title() if curr else ""
        default_url = curr.url().toString() if curr else ""

        dialog = BookmarkDialog(self, default_title, default_url)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            title, url = dialog.get_data()
            if title and url:
                item = QListWidgetItem(title)
                item.setData(Qt.ItemDataRole.UserRole, url)
                self.bookmarks_list.addItem(item)
                self.save_bookmarks_to_file()

    def edit_bookmark(self, item):
        old_url = item.data(Qt.ItemDataRole.UserRole)
        dialog = BookmarkDialog(self, item.text(), old_url)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            title, url = dialog.get_data()
            if title and url:
                item.setText(title)
                item.setData(Qt.ItemDataRole.UserRole, url)
                self.save_bookmarks_to_file()

    def delete_selected_bookmark(self):
        row = self.bookmarks_list.currentRow()
        if row >= 0:
            self.bookmarks_list.takeItem(row)
            self.save_bookmarks_to_file()

    def save_bookmarks_to_file(self):
        data = []
        for i in range(self.bookmarks_list.count()):
            item = self.bookmarks_list.item(i)
            data.append({"title": item.text(), "url": item.data(Qt.ItemDataRole.UserRole)})
        with open(self.bookmarks_path, "w") as f: json.dump(data, f)

    def load_bookmarks_from_file(self):
        self.bookmarks_list.clear()
        if not os.path.exists(self.bookmarks_path): return
        try:
            with open(self.bookmarks_path, "r") as f:
                data = json.load(f)
                for entry in data:
                    item = QListWidgetItem(entry["title"])
                    item.setData(Qt.ItemDataRole.UserRole, entry["url"])
                    self.bookmarks_list.addItem(item)
        except: pass

    def load_bookmark(self, item):
        url = item.data(Qt.ItemDataRole.UserRole)
        self.add_new_tab(QUrl(url), "Bookmark")
        
    def toggle_bookmarks_dock(self):
        if self.bookmarks_dock.isVisible(): self.bookmarks_dock.hide()
        else: self.bookmarks_dock.show()

    # --- STANDARD APP LOGIC ---
    def update_tab_title(self, browser, title):
        idx = self.tabs.indexOf(browser)
        if idx != -1: self.tabs.setTabText(idx, (title[:15] + '..') if len(title) > 15 else title)

    def current_tab_changed(self, i):
        if self.tabs.count() > 0:
            self.update_url_bar(self.tabs.currentWidget().url(), self.tabs.currentWidget())

    def update_url_bar(self, q, browser=None):
        if browser != self.tabs.currentWidget(): return
        self.url_bar.setText("" if q.scheme() == 'file' else q.toString())
        self.check_password_availability()

    def navigate_to_url(self):
        text = self.url_bar.text()
        if not text: return
        if " " in text or "." not in text:
            engines = {
                "Google": "https://www.google.com/search?q=",
                "DuckDuckGo": "https://duckduckgo.com/?q=",
                "Bing": "https://www.bing.com/search?q="
            }
            base = engines.get(self.current_search_engine, engines["Google"])
            url = base + text
        else:
            url = text if text.startswith(('http', 'file')) else 'https://' + text
        self.tabs.currentWidget().setUrl(QUrl(url))

    def handle_download_request(self, download_item):
        path, _ = QFileDialog.getSaveFileName(self, "Save File", download_item.suggestedFileName())
        if path:
            download_item.setDownloadDirectory(os.path.dirname(path))
            download_item.setDownloadFileName(os.path.basename(path))
            download_item.accept()
            download_item.finished.connect(lambda: self.status_bar.showMessage("Download Complete!", 4000))

    # --- PASSWORD LOGIC ---
    def check_password_availability(self):
        domain = self.get_current_domain()
        user, _ = self.pwd_manager.get_credentials(domain)
        if user:
            self.pwd_btn.setStyleSheet("background-color: #1F538D; border: 1px solid #1F538D;")
        else:
            self.pwd_btn.setStyleSheet("background-color: transparent; border: none;")

    def get_current_domain(self):
        if self.tabs.currentWidget():
            qurl = self.tabs.currentWidget().url()
            return urlparse(qurl.toString()).netloc
        return ""

    def show_password_menu(self):
        domain = self.get_current_domain()
        if not domain: return

        menu = QMenu(self)
        user, pwd = self.pwd_manager.get_credentials(domain)

        if user:
            fill_action = QAction(f"Autofill for {user}", self)
            fill_action.triggered.connect(lambda: self.autofill_password(user, pwd))
            menu.addAction(fill_action)
            
            show_action = QAction(f"Show Password", self)
            show_action.triggered.connect(lambda: QMessageBox.information(self, "Password", f"User: {user}\nPass: {pwd}"))
            menu.addAction(show_action)
        else:
            save_action = QAction(f"Save Login for {domain}", self)
            save_action.triggered.connect(lambda: self.save_current_password(domain))
            menu.addAction(save_action)

        menu.exec(self.pwd_btn.mapToGlobal(self.pwd_btn.rect().bottomLeft()))

    def save_current_password(self, domain):
        dialog = LoginDialog(domain, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            u, p = dialog.get_data()
            if u and p:
                self.pwd_manager.save_credentials(domain, u, p)
                self.status_bar.showMessage(f"Saved login for {domain}", 3000)
                self.check_password_availability()

    def autofill_password(self, user, pwd):
        js_code = f"""
        (function() {{
            var passwordInput = document.querySelector('input[type="password"]');
            if (passwordInput) {{
                passwordInput.value = "{pwd}";
                passwordInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
                var inputs = Array.from(document.querySelectorAll('input'));
                var passIndex = inputs.indexOf(passwordInput);
                if (passIndex > 0) {{
                    var userInput = inputs[passIndex - 1];
                    userInput.value = "{user}";
                    userInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
                }}
            }}
        }})();
        """
        self.tabs.currentWidget().page().runJavaScript(js_code)
        self.status_bar.showMessage("Autofill attempted...", 2000)

    # --- SETTINGS ---
    def open_settings(self):
        SettingsDialog(self).exec()

    def load_app_settings(self):
        if os.path.exists(self.settings_path):
            try:
                with open(self.settings_path, 'r') as f:
                    data = json.load(f)
                    self.current_search_engine = data.get("search_engine", "Google")
                    self.current_tab_position = data.get("tab_position", "Top")
            except Exception as e: print(f"Error loading settings: {e}")

    def save_app_settings(self):
        data = { "search_engine": self.current_search_engine, "tab_position": self.current_tab_position }
        with open(self.settings_path, 'w') as f: json.dump(data, f)

    def apply_visual_settings(self):
        pos_map = {
            "Top": QTabWidget.TabPosition.North,
            "Bottom": QTabWidget.TabPosition.South,
            "Left": QTabWidget.TabPosition.West,
            "Right": QTabWidget.TabPosition.East
        }
        self.tabs.setTabPosition(pos_map.get(self.current_tab_position, QTabWidget.TabPosition.North))

if __name__ == "__main__":
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-features=AudioServiceSandbox"
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    app.exec()