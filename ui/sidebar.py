import customtkinter as ctk
from ui.view_manager import ViewManager

class Sidebar(ctk.CTkFrame):
    def __init__(self, parent, on_nav, teacher_name: str = "", **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.on_nav = on_nav

        # Example sidebar items
        for i, (text, frame_class) in enumerate([
            ("Resource Vault", ui.student_widgets.panels.resource_vault_panel.ResourceVaultPanel),
            ("Live Report Card", ui.views.student.live_report_card_ui.LiveReportCardUI),
            ("Setup Wizard", ui.teacher_widgets.setup_wizard.SetupWizard)
        ]):
            button = ctk.CTkButton(self, text=text, command=lambda f=frame_class: on_nav(f))
            button.grid(row=i, column=0, padx=10, pady=5)

class SetupWizard(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Setup Wizard")
        # Add setup wizard content here
