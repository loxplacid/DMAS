"""Multi-language Support - i18n Manager"""
import json
import os

class I18nManager:
    def __init__(self):
        self.current_language = 'en'
        self.translations = self._load_translations()
    
    def _load_translations(self):
        """Load translation files"""
        return {
            'en': {
                'app_title': 'Student Analytics Dashboard',
                'login': 'Login',
                'logout': 'Logout',
                'username': 'Username',
                'password': 'Password',
                'dashboard': 'Dashboard',
                'students': 'Students',
                'teachers': 'Teachers',
                'classes': 'Classes',
                'subjects': 'Subjects',
                'attendance': 'Attendance',
                'fees': 'Fees',
                'library': 'Library',
                'reports': 'Reports',
                'settings': 'Settings',
                'welcome': 'Welcome',
                'admin_portal': 'Administrator Portal',
                'teacher_portal': 'Teacher Portal',
                'student_portal': 'Student Portal',
                'parent_portal': 'Parent Portal',
                'performance': 'Performance',
                'analytics': 'Analytics',
                'timetable': 'Timetable',
                'exam_schedule': 'Exam Schedule',
                'notifications': 'Notifications',
                'profile': 'Profile',
                'save': 'Save',
                'cancel': 'Cancel',
                'submit': 'Submit',
                'delete': 'Delete',
                'edit': 'Edit',
                'add': 'Add',
                'search': 'Search',
                'filter': 'Filter',
                'export': 'Export',
                'import': 'Import',
                'success': 'Success',
                'error': 'Error',
                'warning': 'Warning',
                'info': 'Information'
            },
            'hi': {
                'app_title': 'छात्र विश्लेषण डैशबोर्ड',
                'login': 'लॉगिन',
                'logout': 'लॉगआउट',
                'username': 'उपयोगकर्ता नाम',
                'password': 'पासवर्ड',
                'dashboard': 'डैशबोर्ड',
                'students': 'छात्र',
                'teachers': 'शिक्षक',
                'classes': 'कक्षाएं',
                'subjects': 'विषय',
                'attendance': 'उपस्थिति',
                'fees': 'शुल्क',
                'library': 'पुस्तकालय',
                'reports': 'रिपोर्ट',
                'settings': 'सेटिंग्स',
                'welcome': 'स्वागत है',
                'admin_portal': 'प्रशासक पोर्टल',
                'teacher_portal': 'शिक्षक पोर्टल',
                'student_portal': 'छात्र पोर्टल',
                'parent_portal': 'अभिभावक पोर्टल',
                'performance': 'प्रदर्शन',
                'analytics': 'विश्लेषण',
                'timetable': 'समय सारणी',
                'exam_schedule': 'परीक्षा कार्यक्रम',
                'notifications': 'सूचनाएं',
                'profile': 'प्रोफ़ाइल',
                'save': 'सहेजें',
                'cancel': 'रद्द करें',
                'submit': 'जमा करें',
                'delete': 'हटाएं',
                'edit': 'संपादित करें',
                'add': 'जोड़ें',
                'search': 'खोजें',
                'filter': 'फ़िल्टर',
                'export': 'निर्यात',
                'import': 'आयात',
                'success': 'सफलता',
                'error': 'त्रुटि',
                'warning': 'चेतावनी',
                'info': 'जानकारी'
            },
            'es': {
                'app_title': 'Panel de Análisis de Estudiantes',
                'login': 'Iniciar sesión',
                'logout': 'Cerrar sesión',
                'username': 'Nombre de usuario',
                'password': 'Contraseña',
                'dashboard': 'Panel',
                'students': 'Estudiantes',
                'teachers': 'Profesores',
                'classes': 'Clases',
                'subjects': 'Asignaturas',
                'attendance': 'Asistencia',
                'fees': 'Tarifas',
                'library': 'Biblioteca',
                'reports': 'Informes',
                'settings': 'Configuración',
                'welcome': 'Bienvenido',
                'admin_portal': 'Portal de Administrador',
                'teacher_portal': 'Portal de Profesor',
                'student_portal': 'Portal de Estudiante',
                'parent_portal': 'Portal de Padres',
                'performance': 'Rendimiento',
                'analytics': 'Análisis',
                'timetable': 'Horario',
                'exam_schedule': 'Calendario de Exámenes',
                'notifications': 'Notificaciones',
                'profile': 'Perfil',
                'save': 'Guardar',
                'cancel': 'Cancelar',
                'submit': 'Enviar',
                'delete': 'Eliminar',
                'edit': 'Editar',
                'add': 'Agregar',
                'search': 'Buscar',
                'filter': 'Filtrar',
                'export': 'Exportar',
                'import': 'Importar',
                'success': 'Éxito',
                'error': 'Error',
                'warning': 'Advertencia',
                'info': 'Información'
            }
        }
    
    def set_language(self, lang_code):
        """Set current language"""
        if lang_code in self.translations:
            self.current_language = lang_code
            return True
        return False
    
    def get(self, key, default=None):
        """Get translation for key"""
        return self.translations.get(self.current_language, {}).get(key, default or key)
    
    def get_available_languages(self):
        """Get list of available languages"""
        return {
            'en': 'English',
            'hi': 'हिंदी (Hindi)',
            'es': 'Español (Spanish)'
        }

# Global instance
i18n = I18nManager()

def translate(key):
    """Quick translation function"""
    return i18n.get(key)

def create_language_selector(parent, on_change=None):
    """Create language selector widget"""
    import customtkinter as ctk
    import tkinter as tk
    
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    
    ctk.CTkLabel(frame, text="🌐 Language:", 
                font=ctk.CTkFont(size=11)).pack(side="left", padx=5)
    
    lang_var = tk.StringVar(value=i18n.current_language)
    languages = i18n.get_available_languages()
    
    def on_select(*args):
        i18n.set_language(lang_var.get())
        if on_change:
            on_change()
    
    lang_menu = ctk.CTkOptionMenu(
        frame,
        values=list(languages.keys()),
        variable=lang_var,
        command=lambda x: on_select(),
        width=120
    )
    lang_menu.pack(side="left", padx=5)
    
    return frame
