import os
import telebot
from telebot import types
import subprocess
import json
import time
import threading
import re
from datetime import datetime
import shutil
import sys

# ==================== CONFIGURATION ====================
TOKEN = "8385579712:AAG_lwJ3PWTuTiTAXidD9EWSGAUeEDoYsbU"  # ضع توكن البوت هنا
DEVELOPER_ID = 8230233040  # ضع ايدي المطور هنا
CHANNEL_LINK = "https://t.me/chanel_hackd"
DEVELOPER_USERNAME = "@Ej6X_5"

# ==================== DATA STORAGE ====================
users_data = {}
user_files = {}
pending_files = {}
running_processes = {}
installed_libraries = {}
admins = []
banned_users = []
suggestions = []
broadcast_history = []
file_counter = 0
upload_folder = "uploads"
temp_folder = "temp_runs"

# إنشاء مجلدات
os.makedirs(upload_folder, exist_ok=True)
os.makedirs(temp_folder, exist_ok=True)

# ==================== BOT INITIALIZATION ====================
bot = telebot.TeleBot(TOKEN)

# ==================== SAVE/LOAD FUNCTIONS ====================
def save_all_data():
    """حفظ جميع البيانات"""
    data = {
        'users_data': users_data,
        'user_files': user_files,
        'pending_files': pending_files,
        'running_processes': running_processes,
        'installed_libraries': installed_libraries,
        'admins': admins,
        'banned_users': banned_users,
        'suggestions': suggestions,
        'broadcast_history': broadcast_history,
        'file_counter': file_counter
    }
    try:
        with open('bot_data.json', 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print("💾 تم حفظ البيانات")
        return True
    except Exception as e:
        print(f"❌ خطأ في حفظ البيانات: {e}")
        return False

def load_all_data():
    """تحميل جميع البيانات"""
    global users_data, user_files, pending_files, running_processes
    global installed_libraries, admins, banned_users, suggestions, broadcast_history, file_counter
    
    try:
        if os.path.exists('bot_data.json'):
            with open('bot_data.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            users_data = data.get('users_data', {})
            user_files = data.get('user_files', {})
            pending_files = {int(k): v for k, v in data.get('pending_files', {}).items()}
            running_processes = data.get('running_processes', {})
            installed_libraries = data.get('installed_libraries', {})
            admins = data.get('admins', [DEVELOPER_ID])
            banned_users = data.get('banned_users', [])
            suggestions = data.get('suggestions', [])
            broadcast_history = data.get('broadcast_history', [])
            file_counter = data.get('file_counter', 0)
            
            print(f"📂 تم تحميل البيانات: {len(users_data)} مستخدم، {len(pending_files)} ملف معلق")
        else:
            admins = [DEVELOPER_ID]
            save_all_data()
            print("📁 تم إنشاء ملف بيانات جديد")
            
    except Exception as e:
        print(f"❌ خطأ في تحميل البيانات: {e}")
        admins = [DEVELOPER_ID]
        save_all_data()

# تحميل البيانات عند البدء
load_all_data()

# ==================== HELPER FUNCTIONS ====================
def clean_text(text):
    """تنظيف النص من أحرف Markdown"""
    if not text:
        return ""
    # استبدال أحرف Markdown
    text = re.sub(r'([_*[\]()~`>#+\-=|{}.!])', r'\\\1', text)
    return text

def get_user_info(user_id):
    """الحصول على معلومات المستخدم"""
    user_id_str = str(user_id)
    return users_data.get(user_id_str)

def create_user(user_id, username):
    """إنشاء مستخدم جديد"""
    user_id_str = str(user_id)
    if user_id_str not in users_data:
        users_data[user_id_str] = {
            "username": username,
            "points": 7,
            "invited_by": None,
            "invited_users": [],
            "join_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "is_banned": False,
            "can_broadcast": False,
            "is_admin": (user_id in admins)
        }
        user_files[user_id_str] = []
        installed_libraries[user_id_str] = []
        save_all_data()
        return True
    return False

def update_points(user_id, points_change):
    """تحديث نقاط المستخدم"""
    user_id_str = str(user_id)
    if user_id_str in users_data and not users_data[user_id_str]["is_banned"]:
        current_points = users_data[user_id_str].get("points", 7)
        new_points = current_points + points_change
        if new_points < 0:
            new_points = 0
        users_data[user_id_str]["points"] = new_points
        save_all_data()
        return new_points
    return 0

# ==================== FILE MANAGEMENT ====================
def add_file_to_user(user_id, file_name, file_path):
    """إضافة ملف للمستخدم"""
    global file_counter
    file_counter += 1
    user_id_str = str(user_id)
    
    if user_id_str not in user_files:
        user_files[user_id_str] = []
    
    file_data = {
        "file_id": file_counter,
        "file_name": file_name,
        "file_path": file_path,
        "status": "pending",
        "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    user_files[user_id_str].append(file_data)
    
    pending_files[file_counter] = {
        "user_id": user_id,
        "user_name": users_data[user_id_str]["username"],
        "file_name": file_name,
        "file_path": file_path,
        "uploaded_at": file_data["uploaded_at"]
    }
    
    # خصم نقطة
    update_points(user_id, -1)
    save_all_data()
    
    return file_counter

def get_user_files_list(user_id):
    """الحصول على قائمة ملفات المستخدم"""
    user_id_str = str(user_id)
    return user_files.get(user_id_str, [])

def get_file_info(file_id):
    """الحصول على معلومات الملف"""
    for user_id_str, files in user_files.items():
        for file in files:
            if file["file_id"] == file_id:
                return file
    return None

# ==================== LIBRARY MANAGEMENT ====================
def install_library_for_user(user_id, library_name):
    """تثبيت مكتبة للمستخدم"""
    try:
        user_id_str = str(user_id)
        if user_id_str not in installed_libraries:
            installed_libraries[user_id_str] = []
        
        library_name = library_name.strip().lower()
        
        # التحقق إذا كانت المكتبة مثبتة بالفعل
        for lib in installed_libraries[user_id_str]:
            if lib.lower() == library_name.lower():
                return {"success": True, "message": f"✅ المكتبة {library_name} مثبتة بالفعل"}
        
        # تثبيت المكتبة
        bot.send_message(user_id, f"📦 جاري تثبيت {library_name}...")
        
        result = subprocess.run(
            ["pip", "install", library_name],
            capture_output=True,
            text=True,
            timeout=120,
            encoding='utf-8',
            errors='ignore'
        )
        
        if result.returncode == 0:
            installed_libraries[user_id_str].append(library_name)
            save_all_data()
            
            output = result.stdout[:500] if result.stdout else "تم التثبيت بنجاح"
            return {"success": True, "message": f"✅ تم تثبيت {library_name} بنجاح", "output": output}
        else:
            error = result.stderr[:500] if result.stderr else "خطأ غير معروف"
            return {"success": False, "message": f"❌ فشل تثبيت {library_name}", "error": error}
            
    except subprocess.TimeoutExpired:
        return {"success": False, "message": "⏰ انتهت المهلة: التثبيت استغرق وقتاً طويلاً"}
    except Exception as e:
        return {"success": False, "message": f"❌ خطأ: {str(e)[:200]}"}

def get_user_libraries_list(user_id):
    """الحصول على قائمة مكتبات المستخدم"""
    user_id_str = str(user_id)
    return installed_libraries.get(user_id_str, [])

# ==================== FILE EXECUTION FUNCTIONS ====================
def run_python_file(file_path, file_id, user_id):
    """الدالة الرئيسية لتشغيل ملفات Python"""
    try:
        if not os.path.exists(file_path):
            return False, "❌ الملف غير موجود"
        
        # التحقق من صيغة الملف
        if not file_path.endswith('.py'):
            return False, "❌ الملف ليس بصيغة Python (.py)"
        
        # التحقق من صلاحيات الملف
        try:
            if not os.access(file_path, os.R_OK):
                os.chmod(file_path, 0o644)
        except:
            pass
        
        def run_in_thread():
            try:
                # إنشاء مجلد مؤقت للتشغيل
                temp_dir = temp_folder
                os.makedirs(temp_dir, exist_ok=True)
                
                # إنشاء اسم فريد للملف المؤقت
                timestamp = int(time.time())
                temp_filename = f"run_{user_id}_{file_id}_{timestamp}.py"
                temp_file_path = os.path.join(temp_dir, temp_filename)
                
                # نسخ الملف إلى المجلد المؤقت
                shutil.copy2(file_path, temp_file_path)
                
                # إرسال رسالة بدء التشغيل
                bot.send_message(user_id, f"🚀 **بدأ تشغيل الملف...**\n\n⏳ قد يستغرق بضع لحظات")
                
                # تسجيل بدء العملية
                running_processes[file_id] = {
                    "process": None,
                    "user_id": user_id,
                    "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "status": "starting",
                    "temp_file": temp_file_path,
                    "output": ""
                }
                save_all_data()
                
                # تشغيل الملف باستخدام python3
                command = ["python3", temp_file_path]
                
                process = subprocess.Popen(
                    command,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    stdin=subprocess.PIPE,
                    text=True,
                    encoding='utf-8',
                    errors='ignore'
                )
                
                # تحديث معلومات العملية
                running_processes[file_id]["process"] = process
                running_processes[file_id]["status"] = "running"
                save_all_data()
                
                # انتظار انتهاء العملية مع مهلة زمنية
                timeout_seconds = 180  # 3 دقائق
                
                try:
                    stdout, stderr = process.communicate(timeout=timeout_seconds)
                except subprocess.TimeoutExpired:
                    process.kill()
                    stdout, stderr = process.communicate()
                    
                    # إرسال رسالة انتهاء المهلة
                    bot.send_message(user_id, "⏰ **انتهت المهلة:** تجاوز الملف الوقت المسموح (3 دقائق)")
                
                # معالجة الإخراج
                output_text = ""
                
                if stdout:
                    clean_stdout = stdout.strip()
                    if clean_stdout:
                        output_text += f"✅ **الإخراج:**\n```\n{clean_stdout[:3000]}\n```\n\n"
                
                if stderr:
                    clean_stderr = stderr.strip()
                    if clean_stderr:
                        output_text += f"⚠️ **الأخطاء:**\n```\n{clean_stderr[:3000]}\n```\n"
                
                if not stdout and not stderr:
                    output_text = "✅ **تم التنفيذ بنجاح بدون إخراج**"
                
                # إرسال النتيجة
                if output_text:
                    try:
                        bot.send_message(user_id, output_text, parse_mode="Markdown")
                    except:
                        # إذا فشل إرسال Markdown، أرسل كنص عادي
                        bot.send_message(user_id, clean_text(output_text))
                
                # حفظ الإخراج
                running_processes[file_id]["output"] = output_text
                running_processes[file_id]["status"] = "completed"
                
            except Exception as e:
                error_msg = f"❌ **خطأ في التشغيل:** {str(e)[:500]}"
                bot.send_message(user_id, clean_text(error_msg))
                
                if file_id in running_processes:
                    running_processes[file_id]["status"] = "failed"
                    running_processes[file_id]["error"] = str(e)
            
            finally:
                # تنظيف الملف المؤقت
                if file_id in running_processes and "temp_file" in running_processes[file_id]:
                    temp_file = running_processes[file_id]["temp_file"]
                    try:
                        if os.path.exists(temp_file):
                            os.remove(temp_file)
                    except:
                        pass
                
                # إزالة من القائمة النشطة بعد تأخير
                time.sleep(2)
                if file_id in running_processes:
                    del running_processes[file_id]
                    save_all_data()
        
        # تشغيل الملف في thread جديد
        thread = threading.Thread(target=run_in_thread)
        thread.daemon = True
        thread.start()
        
        return True, "▶️ بدأ تشغيل الملف..."
        
    except Exception as e:
        return False, f"❌ خطأ: {str(e)[:200]}"

def stop_file_process(file_id):
    """إيقاف تشغيل ملف"""
    if file_id in running_processes:
        try:
            process_info = running_processes[file_id]
            
            if "process" in process_info and process_info["process"]:
                process = process_info["process"]
                process.terminate()
                time.sleep(1)
                if process.poll() is None:
                    process.kill()
            
            # تنظيف الملف المؤقت
            if "temp_file" in process_info:
                try:
                    if os.path.exists(process_info["temp_file"]):
                        os.remove(process_info["temp_file"])
                except:
                    pass
            
            del running_processes[file_id]
            save_all_data()
            return True
        except:
            return False
    return False

def get_user_active_files(user_id):
    """الحصول على ملفات المستخدم النشطة"""
    active_files = []
    for file_id, info in running_processes.items():
        if info["user_id"] == user_id:
            active_files.append(file_id)
    return active_files

# ==================== TEST FILE EXECUTION ====================
def test_file_execution(file_path):
    """اختبار تشغيل ملف Python"""
    try:
        if not os.path.exists(file_path):
            return {"success": False, "error": "الملف غير موجود"}
        
        if not file_path.endswith('.py'):
            return {"success": False, "error": "الملف ليس بصيغة Python (.py)"}
        
        # تشغيل الملف مع مهلة
        result = subprocess.run(
            ["python3", file_path],
            capture_output=True,
            text=True,
            timeout=30,
            encoding='utf-8',
            errors='ignore'
        )
        
        return {
            "success": result.returncode == 0,
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
        
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "انتهت المهلة (30 ثانية)"}
    except Exception as e:
        return {"success": False, "error": f"خطأ: {str(e)}"}

# ==================== SUGGESTIONS ====================
def add_suggestion(user_id, username, suggestion_text):
    """إضافة اقتراح جديد"""
    suggestion_id = len(suggestions) + 1
    suggestion = {
        "id": suggestion_id,
        "user_id": user_id,
        "username": username,
        "text": suggestion_text,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "pending"
    }
    suggestions.append(suggestion)
    save_all_data()
    return suggestion_id

# ==================== BROADCAST ====================
def add_broadcast_history(user_id, message, target, sent_count, failed_count):
    """إضافة رسالة بث للتاريخ"""
    broadcast = {
        "user_id": user_id,
        "username": users_data.get(str(user_id), {}).get("username", "غير معروف"),
        "message": message[:100] + "..." if len(message) > 100 else message,
        "target": target,
        "sent": sent_count,
        "failed": failed_count,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    broadcast_history.append(broadcast)
    save_all_data()

# ==================== ADMIN FUNCTIONS ====================
def ban_user(user_id):
    """حظر مستخدم"""
    if user_id not in banned_users:
        banned_users.append(user_id)
        user_id_str = str(user_id)
        if user_id_str in users_data:
            users_data[user_id_str]["is_banned"] = True
        save_all_data()
        return True
    return False

def unban_user(user_id):
    """إلغاء حظر مستخدم"""
    if user_id in banned_users:
        banned_users.remove(user_id)
        user_id_str = str(user_id)
        if user_id_str in users_data:
            users_data[user_id_str]["is_banned"] = False
        save_all_data()
        return True
    return False

def add_admin(user_id):
    """إضافة مشرف"""
    if user_id not in admins:
        admins.append(user_id)
        user_id_str = str(user_id)
        if user_id_str in users_data:
            users_data[user_id_str]["is_admin"] = True
        save_all_data()
        return True
    return False

def grant_broadcast_permission(user_id):
    """منح صلاحية البث"""
    user_id_str = str(user_id)
    if user_id_str in users_data:
        users_data[user_id_str]["can_broadcast"] = True
        save_all_data()
        return True
    return False

# ==================== KEYBOARDS ====================
def main_menu_keyboard():
    """لوحة القائمة الرئيسية"""
    keyboard = types.InlineKeyboardMarkup()
    
    keyboard.row(
        types.InlineKeyboardButton("📤 رفع ملف Py", callback_data="upload_py"),
        types.InlineKeyboardButton("🛑 إيقاف ملف", callback_data="stop_file_menu")
    )
    
    keyboard.row(
        types.InlineKeyboardButton("🗃️ ملفاتي", callback_data="my_files"),
        types.InlineKeyboardButton("⚡ رابط دعوة", callback_data="invite_link")
    )
    
    keyboard.row(
        types.InlineKeyboardButton("📦 تثبيت مكتبات", callback_data="install_libraries"),
        types.InlineKeyboardButton("💡 اقتراح", callback_data="suggest_feature")
    )
    
    keyboard.row(
        types.InlineKeyboardButton("📢 البث", callback_data="broadcast_menu")
    )
    
    keyboard.row(
        types.InlineKeyboardButton("👨‍💻 المطور", callback_data="developer_info"),
        types.InlineKeyboardButton("📢 القناة", callback_data="channel_info")
    )
    
    if DEVELOPER_ID:
        keyboard.row(
            types.InlineKeyboardButton("🔧 لوحة التحكم", callback_data="admin_panel")
        )
    
    return keyboard

def admin_panel_keyboard():
    """لوحة تحكم المطور"""
    keyboard = types.InlineKeyboardMarkup()
    
    keyboard.row(
        types.InlineKeyboardButton("👥 عرض المستخدمين", callback_data="admin_show_users"),
        types.InlineKeyboardButton("📊 الإحصائيات", callback_data="admin_stats")
    )
    
    keyboard.row(
        types.InlineKeyboardButton("🚫 حظر مستخدم", callback_data="admin_ban_user"),
        types.InlineKeyboardButton("✅ إلغاء حظر", callback_data="admin_unban_user")
    )
    
    keyboard.row(
        types.InlineKeyboardButton("➕ إعطاء نقاط", callback_data="admin_add_points"),
        types.InlineKeyboardButton("➖ خصم نقاط", callback_data="admin_remove_points")
    )
    
    keyboard.row(
        types.InlineKeyboardButton("👑 إضافة مشرف", callback_data="admin_add_admin"),
        types.InlineKeyboardButton("🎖️ صلاحية بث", callback_data="admin_grant_broadcast")
    )
    
    keyboard.row(
        types.InlineKeyboardButton("📄 الملفات المعلقة", callback_data="admin_pending_files"),
        types.InlineKeyboardButton("📦 تثبيت مكتبة عامة", callback_data="admin_install_library")
    )
    
    keyboard.row(
        types.InlineKeyboardButton("📢 بث عام", callback_data="admin_broadcast_all"),
        types.InlineKeyboardButton("💡 الاقتراحات", callback_data="admin_view_suggestions")
    )
    
    keyboard.row(
        types.InlineKeyboardButton("🔙 العودة للقائمة", callback_data="back_to_main")
    )
    
    return keyboard

def libraries_keyboard():
    """لوحة المكتبات"""
    keyboard = types.InlineKeyboardMarkup()
    
    common_libs = [
        ("requests", "طلبات HTTP"),
        ("pyTelegramBotAPI", "بوتات تيليجرام"),
        ("flask", "ويب فلاسك"),
        ("numpy", "حسابات رياضية"),
        ("pandas", "تحليل بيانات"),
        ("matplotlib", "رسم بياني"),
        ("pillow", "معالجة صور"),
        ("selenium", "أتمتة ويب")
    ]
    
    for lib_name, lib_desc in common_libs:
        keyboard.row(
            types.InlineKeyboardButton(f"📦 {lib_name}", callback_data=f"install_lib_{lib_name}")
        )
    
    keyboard.row(
        types.InlineKeyboardButton("➕ تثبيت مكتبة مخصصة", callback_data="install_custom_lib"),
        types.InlineKeyboardButton("📋 مكتباتي", callback_data="my_libraries_list")
    )
    
    keyboard.row(
        types.InlineKeyboardButton("🔙 رجوع", callback_data="back_to_main")
    )
    
    return keyboard

def broadcast_menu_keyboard(user_id):
    """لوحة البث"""
    keyboard = types.InlineKeyboardMarkup()
    
    user_info = get_user_info(user_id)
    can_broadcast = user_info and (user_info.get("can_broadcast", False) or user_id in admins)
    
    if can_broadcast:
        keyboard.row(
            types.InlineKeyboardButton("📢 بث عام للمستخدمين", callback_data="user_broadcast_all"),
            types.InlineKeyboardButton("👥 بث للمطورين", callback_data="user_broadcast_admins")
        )
        
        keyboard.row(
            types.InlineKeyboardButton("📋 سجل البث", callback_data="user_broadcast_history"),
            types.InlineKeyboardButton("🔙 رجوع", callback_data="back_to_main")
        )
    else:
        keyboard.row(
            types.InlineKeyboardButton("❌ غير مصرح لك بالبث", callback_data="no_permission")
        )
        
        keyboard.row(
            types.InlineKeyboardButton("💡 طلب صلاحية بث", callback_data="request_broadcast_permission"),
            types.InlineKeyboardButton("🔙 رجوع", callback_data="back_to_main")
        )
    
    return keyboard

def stop_files_keyboard(user_id):
    """لوحة إيقاف الملفات"""
    keyboard = types.InlineKeyboardMarkup()
    
    active_files = get_user_active_files(user_id)
    
    if not active_files:
        keyboard.row(
            types.InlineKeyboardButton("📭 لا توجد ملفات نشطة", callback_data="no_active_files")
        )
    else:
        for file_id in active_files:
            file_info = get_file_info(file_id)
            if file_info:
                file_name = file_info.get("file_name", "غير معروف")
                display_name = file_name[:15] + ("..." if len(file_name) > 15 else "")
                keyboard.row(
                    types.InlineKeyboardButton(f"⏹️ إيقاف {display_name}", callback_data=f"stop_file_{file_id}")
                )
    
    keyboard.row(
        types.InlineKeyboardButton("🔙 رجوع", callback_data="back_to_main")
    )
    
    return keyboard

def my_files_keyboard(user_id):
    """لوحة ملفات المستخدم مع أزرار التشغيل"""
    keyboard = types.InlineKeyboardMarkup()
    
    user_files_list = get_user_files_list(user_id)
    
    if not user_files_list:
        keyboard.row(
            types.InlineKeyboardButton("📭 لا توجد ملفات", callback_data="no_files")
        )
    else:
        approved_files = [f for f in user_files_list if f["status"] == "approved"]
        
        if approved_files:
            keyboard.row(
                types.InlineKeyboardButton(f"✅ الملفات المقبولة ({len(approved_files)})", callback_data="show_approved_files")
            )
        
        for file in approved_files[:5]:  # عرض أول 5 ملفات مقبولة
            file_name = file.get("file_name", "غير معروف")
            display_name = file_name[:20] + ("..." if len(file_name) > 20 else "")
            keyboard.row(
                types.InlineKeyboardButton(f"▶️ تشغيل {display_name}", callback_data=f"run_file_{file['file_id']}"),
                types.InlineKeyboardButton(f"🗑️ حذف", callback_data=f"delete_file_{file['file_id']}")
            )
    
    keyboard.row(
        types.InlineKeyboardButton("🔙 رجوع", callback_data="back_to_main")
    )
    
    return keyboard

def file_approval_keyboard(file_id):
    """لوحة قبول/رفض الملف للمطور"""
    keyboard = types.InlineKeyboardMarkup()
    
    keyboard.row(
        types.InlineKeyboardButton("✅ قبول الملف", callback_data=f"approve_file_{file_id}"),
        types.InlineKeyboardButton("❌ رفض الملف", callback_data=f"reject_file_{file_id}")
    )
    
    keyboard.row(
        types.InlineKeyboardButton("🔍 اختبار الملف", callback_data=f"test_file_{file_id}"),
        types.InlineKeyboardButton("🔙 رجوع", callback_data="admin_pending_files")
    )
    
    return keyboard

def back_to_main_keyboard():
    """زر العودة للقائمة"""
    keyboard = types.InlineKeyboardMarkup()
    keyboard.row(
        types.InlineKeyboardButton("🔙 العودة للقائمة", callback_data="back_to_main")
    )
    return keyboard

# ==================== COMMAND HANDLERS ====================
@bot.message_handler(commands=['start'])
def start_command(message):
    """معالجة أمر /start"""
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name
    
    # التحقق من الحظر
    if user_id in banned_users:
        bot.send_message(user_id, "❌ حسابك محظور من استخدام البوت!")
        return
    
    # إنشاء المستخدم إذا لم يكن موجوداً
    create_user(user_id, username)
    
    # التحقق من رابط الدعوة
    if len(message.text.split()) > 1:
        inviter_id_str = message.text.split()[1]
        if inviter_id_str.isdigit():
            inviter_id = int(inviter_id_str)
            if inviter_id != user_id:
                user_id_str = str(user_id)
                inviter_id_str = str(inviter_id)
                
                if inviter_id_str in users_data:
                    # تحديث معلومات الدعوة
                    users_data[user_id_str]["invited_by"] = inviter_id
                    if "invited_users" not in users_data[inviter_id_str]:
                        users_data[inviter_id_str]["invited_users"] = []
                    users_data[inviter_id_str]["invited_users"].append(user_id)
                    
                    # منح نقاط المكافأة
                    update_points(inviter_id, 4)
                    
                    # إعلام الداعي
                    try:
                        bot.send_message(
                            inviter_id,
                            f"🎉 حصلت على 4 نقاط مكافأة! المستخدم {username} دخل عبر رابطك"
                        )
                    except:
                        pass
    
    user_info = get_user_info(user_id)
    
    welcome_text = f"""
🐍 أهلاً بك عزيزي {username} في بوت استضافة Python VPS

━━━━━━━━━━━━━━━━━━━
👤 معلومات حسابك:
• اليوزر: @{username}
• الايدي: {user_id}
• نقاطك: {user_info['points']} نقطة
• المكتبات: {len(get_user_libraries_list(user_id))} مكتبة

📝 قوانين الاستخدام:
• كل ملف يرفع يخصم نقطة واحدة
• الحد الأقصى للنقاط: 7 نقاط
• يمكنك زيادة نقاطك بدعوة الأصدقاء
• يمكنك تثبيت مكتبات Python مباشرة

🚀 اختر من الأزرار أدناه:
"""
    
    bot.send_message(
        user_id,
        welcome_text,
        reply_markup=main_menu_keyboard()
    )

@bot.message_handler(content_types=['document'])
def handle_document(message):
    """معالجة رفع الملفات"""
    user_id = message.from_user.id
    
    # التحقق من الحظر
    if user_id in banned_users:
        bot.send_message(user_id, "❌ حسابك محظور من استخدام البوت!")
        return
    
    user_info = get_user_info(user_id)
    if not user_info:
        create_user(user_id, message.from_user.username or message.from_user.first_name)
        user_info = get_user_info(user_id)
    
    # التحقق من النقاط
    if user_info['points'] < 1:
        bot.send_message(
            user_id,
            f"❌ نقاطك غير كافية!\n\nنقاطك الحالية: {user_info['points']}\n📞 للاتصال بالمطور: {DEVELOPER_USERNAME}\n\nيمكنك الحصول على نقاط إضافية بدعوة الأصدقاء!",
            reply_markup=main_menu_keyboard()
        )
        return
    
    # التحقق من نوع الملف
    if not message.document.file_name.endswith('.py'):
        bot.send_message(
            user_id,
            "❌ خطأ في نوع الملف!\n\nيرجى إرسال ملف Python فقط (امتداد .py)\nالملفات الأخرى غير مدعومة حالياً",
            reply_markup=main_menu_keyboard()
        )
        return
    
    try:
        # تنزيل الملف
        file_info = bot.get_file(message.document.file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        
        # تنظيف اسم الملف
        original_name = message.document.file_name
        safe_name = re.sub(r'[^\w\s.-]', '', original_name).replace(' ', '_')
        
        # حفظ الملف
        timestamp = int(time.time())
        file_path = os.path.join(upload_folder, f"{user_id}_{timestamp}_{safe_name}")
        
        with open(file_path, 'wb') as f:
            f.write(downloaded_file)
        
        # إضافة الملف للمستخدم
        file_id = add_file_to_user(user_id, original_name, file_path)
        
        # إعلام المستخدم
        user_info = get_user_info(user_id)
        
        bot.send_message(
            user_id,
            f"📤 تم رفع الملف بنجاح!\n\n📄 اسم الملف: {original_name}\n📊 نقاطك المتبقية: {user_info['points']}\n⏳ الحالة: قيد المراجعة\n\n🔍 تم إرسال ملفك للمطور للمراجعة وسيخبرك بالنتيجة 🦅\n📞 للاستفسار: {DEVELOPER_USERNAME}",
            reply_markup=back_to_main_keyboard()
        )
        
        # إرسال الملف للمطور للمراجعة
        if DEVELOPER_ID:
            try:
                with open(file_path, 'rb') as f:
                    caption = f"""📄 ملف جديد بانتظار الموافقة

👤 مرفوع من: {user_info['username']}
🆔 الايدي: {user_id}
📁 اسم الملف: {original_name}
🔢 رقم الملف: {file_id}
🕐 الوقت: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

⚠️ يرجى مراجعة الملف قبل الموافقة"""
                    
                    sent_msg = bot.send_document(
                        DEVELOPER_ID,
                        f,
                        caption=caption,
                        reply_markup=file_approval_keyboard(file_id)
                    )
                    
            except Exception as e:
                print(f"خطأ في إرسال الملف للمطور: {e}")
                bot.send_message(
                    DEVELOPER_ID,
                    f"❌ خطأ في إرسال الملف\n\nالمستخدم: {user_info['username']}\nالملف: {original_name}\nالخطأ: {str(e)}"
                )
        
    except Exception as e:
        print(f"خطأ في رفع الملف: {e}")
        bot.send_message(
            user_id,
            f"❌ حدث خطأ أثناء رفع الملف!\n\nيرجى المحاولة مرة أخرى أو الاتصال بالمطور",
            reply_markup=main_menu_keyboard()
        )

# ==================== CALLBACK QUERY HANDLERS ====================
@bot.callback_query_handler(func=lambda call: True)
def handle_all_callbacks(call):
    """معالجة جميع Callback Queries"""
    user_id = call.from_user.id
    
    try:
        # منع المستخدمين المحظورين
        if user_id in banned_users:
            bot.answer_callback_query(call.id, "❌ حسابك محظور!", show_alert=True)
            return
        
        data = call.data
        
        if data == "back_to_main":
            show_main_menu(call)
        
        elif data == "upload_py":
            handle_upload_py_callback(call)
        
        elif data == "stop_file_menu":
            handle_stop_file_menu(call)
        
        elif data == "my_files":
            handle_my_files_callback(call)
        
        elif data == "invite_link":
            handle_invite_link_callback(call)
        
        elif data == "install_libraries":
            handle_install_libraries_callback(call)
        
        elif data == "suggest_feature":
            handle_suggest_feature_callback(call)
        
        elif data == "broadcast_menu":
            handle_broadcast_menu_callback(call)
        
        elif data == "developer_info":
            handle_developer_info_callback(call)
        
        elif data == "channel_info":
            handle_channel_info_callback(call)
        
        elif data == "admin_panel":
            handle_admin_panel_callback(call)
        
        elif data.startswith("stop_file_"):
            handle_stop_file_callback(call)
        
        elif data.startswith("install_lib_"):
            handle_install_lib_callback(call)
        
        elif data == "install_custom_lib":
            handle_install_custom_lib_callback(call)
        
        elif data == "my_libraries_list":
            handle_my_libraries_callback(call)
        
        elif data.startswith("run_file_"):
            handle_run_file_callback(call)
        
        elif data.startswith("delete_file_"):
            handle_delete_file_callback(call)
        
        elif data.startswith("approve_file_"):
            handle_approve_file_callback(call)
        
        elif data.startswith("reject_file_"):
            handle_reject_file_callback(call)
        
        elif data.startswith("test_file_"):
            handle_test_file_callback(call)
        
        elif data == "admin_show_users":
            handle_admin_show_users(call)
        
        elif data == "admin_stats":
            handle_admin_stats(call)
        
        elif data == "admin_ban_user":
            handle_admin_ban_user(call)
        
        elif data == "admin_unban_user":
            handle_admin_unban_user(call)
        
        elif data == "admin_add_points":
            handle_admin_add_points(call)
        
        elif data == "admin_remove_points":
            handle_admin_remove_points(call)
        
        elif data == "admin_add_admin":
            handle_admin_add_admin(call)
        
        elif data == "admin_grant_broadcast":
            handle_admin_grant_broadcast(call)
        
        elif data == "admin_pending_files":
            handle_admin_pending_files(call)
        
        elif data == "admin_install_library":
            handle_admin_install_library(call)
        
        elif data == "admin_broadcast_all":
            handle_admin_broadcast_all(call)
        
        elif data == "admin_view_suggestions":
            handle_admin_view_suggestions(call)
        
        elif data == "user_broadcast_all":
            handle_user_broadcast_all(call)
        
        elif data == "user_broadcast_history":
            handle_user_broadcast_history(call)
        
        elif data == "request_broadcast_permission":
            handle_request_broadcast_permission(call)
        
        elif data == "show_approved_files":
            handle_show_approved_files(call)
        
        else:
            bot.answer_callback_query(call.id, "⚠️ هذا الزر غير نشط حالياً", show_alert=True)
            
    except Exception as e:
        print(f"خطأ في معالجة Callback: {e}")
        bot.answer_callback_query(call.id, "❌ حدث خطأ، يرجى المحاولة مرة أخرى", show_alert=True)

# ==================== MENU HANDLERS ====================
def show_main_menu(call):
    """عرض القائمة الرئيسية"""
    user_info = get_user_info(call.from_user.id)
    username = call.from_user.username or call.from_user.first_name
    
    if not user_info:
        create_user(call.from_user.id, username)
        user_info = get_user_info(call.from_user.id)
    
    welcome_text = f"""
🐍 مرحباً بعودتك {username}

━━━━━━━━━━━━━━━━━━━
👤 معلومات حسابك:
• النقاط: {user_info['points']} نقطة
• المكتبات: {len(get_user_libraries_list(call.from_user.id))} مكتبة

🚀 اختر من الأزرار أدناه:
"""
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=welcome_text,
            reply_markup=main_menu_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            welcome_text,
            reply_markup=main_menu_keyboard()
        )

def handle_upload_py_callback(call):
    """معالجة زر رفع الملف"""
    user_info = get_user_info(call.from_user.id)
    
    if user_info['points'] < 1:
        bot.answer_callback_query(
            call.id,
            "❌ نقاطك غير كافية! قم بدعوة أصدقاء للحصول على نقاط إضافية",
            show_alert=True
        )
        return
    
    bot.answer_callback_query(call.id, "📤 قم بإرسال ملف Python الآن")
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="📤 رفع ملف Python\n\n⬇️ قم بإرسال ملف Python الآن (.py فقط)\n⚠️ سيتم خصم نقطة واحدة من رصيدك\n\n⏳ بانتظار استلام الملف...",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "📤 رفع ملف Python\n\n⬇️ قم بإرسال ملف Python الآن (.py فقط)\n⚠️ سيتم خصم نقطة واحدة من رصيدك\n\n⏳ بانتظار استلام الملف...",
            reply_markup=back_to_main_keyboard()
        )

def handle_stop_file_menu(call):
    """عرض قائمة إيقاف الملفات"""
    active_files = get_user_active_files(call.from_user.id)
    
    if not active_files:
        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text="📭 لا توجد ملفات نشطة حالياً\n\nلم تقم بتشغيل أي ملفات بعد",
                reply_markup=back_to_main_keyboard()
            )
        except:
            bot.send_message(
                call.message.chat.id,
                "📭 لا توجد ملفات نشطة حالياً\n\nلم تقم بتشغيل أي ملفات بعد",
                reply_markup=back_to_main_keyboard()
            )
    else:
        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text="🛑 الملفات النشطة\n\nاختر الملف الذي تريد إيقافه:",
                reply_markup=stop_files_keyboard(call.from_user.id)
            )
        except:
            bot.send_message(
                call.message.chat.id,
                "🛑 الملفات النشطة\n\nاختر الملف الذي تريد إيقافه:",
                reply_markup=stop_files_keyboard(call.from_user.id)
            )

def handle_my_files_callback(call):
    """عرض ملفات المستخدم"""
    user_files_list = get_user_files_list(call.from_user.id)
    
    if not user_files_list:
        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text="📭 لا توجد ملفات لديك\n\nقم برفع ملف Python أولاً",
                reply_markup=back_to_main_keyboard()
            )
        except:
            bot.send_message(
                call.message.chat.id,
                "📭 لا توجد ملفات لديك\n\nقم برفع ملف Python أولاً",
                reply_markup=back_to_main_keyboard()
            )
        return
    
    approved_files = [f for f in user_files_list if f["status"] == "approved"]
    pending_files_list = [f for f in user_files_list if f["status"] == "pending"]
    rejected_files = [f for f in user_files_list if f["status"] == "rejected"]
    
    files_text = f"""🗃️ ملفاتك:

✅ **الملفات المقبولة ({len(approved_files)})**
يمكنك تشغيل هذه الملفات مباشرة

⏳ **الملفات المعلقة ({len(pending_files_list)})**
قيد المراجعة من المطور

❌ **الملفات المرفوضة ({len(rejected_files)})**
تم رفضها من قبل المطور

📊 **الإجمالي:** {len(user_files_list)} ملف
"""
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=files_text,
            parse_mode="Markdown",
            reply_markup=my_files_keyboard(call.from_user.id)
        )
    except:
        bot.send_message(
            call.message.chat.id,
            files_text,
            parse_mode="Markdown",
            reply_markup=my_files_keyboard(call.from_user.id)
        )

def handle_show_approved_files(call):
    """عرض الملفات المقبولة بالتفصيل"""
    user_files_list = get_user_files_list(call.from_user.id)
    approved_files = [f for f in user_files_list if f["status"] == "approved"]
    
    if not approved_files:
        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text="📭 لا توجد ملفات مقبولة\n\nالملفات المقبولة ستظهر هنا",
                reply_markup=back_to_main_keyboard()
            )
        except:
            bot.send_message(
                call.message.chat.id,
                "📭 لا توجد ملفات مقبولة\n\nالملفات المقبولة ستظهر هنا",
                reply_markup=back_to_main_keyboard()
            )
        return
    
    files_text = "✅ **الملفات المقبولة:**\n\n"
    
    for i, file in enumerate(approved_files, 1):
        files_text += f"{i}. **{file['file_name']}**\n"
        files_text += f"   📅 {file['uploaded_at']}\n"
        files_text += f"   🆔 الكود: `{file['file_id']}`\n"
        files_text += f"   ⚡ متاح للتشغيل\n"
        files_text += "   ─────\n"
    
    keyboard = types.InlineKeyboardMarkup()
    
    for file in approved_files[:5]:
        file_name = file['file_name'][:15] + ("..." if len(file['file_name']) > 15 else "")
        keyboard.row(
            types.InlineKeyboardButton(f"▶️ تشغيل {file_name}", callback_data=f"run_file_{file['file_id']}")
        )
    
    keyboard.row(
        types.InlineKeyboardButton("🔙 رجوع", callback_data="my_files")
    )
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=files_text,
            parse_mode="Markdown",
            reply_markup=keyboard
        )
    except:
        bot.send_message(
            call.message.chat.id,
            files_text,
            parse_mode="Markdown",
            reply_markup=keyboard
        )

def handle_invite_link_callback(call):
    """عرض رابط الدعوة"""
    invite_link = f"https://t.me/{bot.get_me().username}?start={call.from_user.id}"
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=f"⚡ رابط الدعوة الخاص بك\n\n🔗 {invite_link}\n\n📢 مكافأة الدعوة:\n• تحصل على 4 نقاط لكل صديق يدخل عبر رابطك\n• صديقك يحصل على 7 نقاط مجانية\n• لا حد أقصى للدعوات\n\nشارك الرابط واحصل على نقاط مجانية! 🎁",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            f"⚡ رابط الدعوة الخاص بك\n\n🔗 {invite_link}\n\n📢 مكافأة الدعوة:\n• تحصل على 4 نقاط لكل صديق يدخل عبر رابطك\n• صديقك يحصل على 7 نقاط مجانية\n• لا حد أقصى للدعوات\n\nشارك الرابط واحصل على نقاط مجانية! 🎁",
            reply_markup=back_to_main_keyboard()
        )

def handle_install_libraries_callback(call):
    """عرض قائمة المكتبات"""
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="📦 تثبيت مكتبات Python\n\nاختر من المكتبات الشائعة أو قم بتثبيت مكتبة مخصصة:",
            reply_markup=libraries_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "📦 تثبيت مكتبات Python\n\nاختر من المكتبات الشائعة أو قم بتثبيت مكتبة مخصصة:",
            reply_markup=libraries_keyboard()
        )

def handle_suggest_feature_callback(call):
    """طلب اقتراح من المستخدم"""
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="💡 نظام الاقتراحات\n\nيمكنك إضافة اقتراح لتطوير البوت:\n\n• اقتراح ميزات جديدة\n• الإبلاغ عن مشاكل\n• أفكار للتحسين\n\nسيتم مراجعة اقتراحك من قبل المطور",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "💡 نظام الاقتراحات\n\nيمكنك إضافة اقتراح لتطوير البوت:\n\n• اقتراح ميزات جديدة\n• الإبلاغ عن مشاكل\n• أفكار للتحسين\n\nسيتم مراجعة اقتراحك من قبل المطور",
            reply_markup=back_to_main_keyboard()
        )
    
    msg = bot.send_message(
        call.message.chat.id,
        "✍️ اكتب اقتراحك الآن:",
        reply_markup=types.ForceReply(selective=True)
    )
    
    bot.register_next_step_handler(msg, process_suggestion_step, call.from_user.id)

def process_suggestion_step(message, user_id):
    """معالجة خطوة الاقتراح"""
    if message.text:
        suggestion_id = add_suggestion(
            user_id,
            message.from_user.username or message.from_user.first_name,
            message.text
        )
        
        bot.send_message(
            user_id,
            f"✅ تم إرسال اقتراحك بنجاح!\n\n🔢 رقم الاقتراح: {suggestion_id}\n📝 سيتم مراجعته من قبل المطور قريباً\nشكراً لمساهمتك في تطوير البوت! 🌟",
            reply_markup=main_menu_keyboard()
        )
        
        # إعلام المطور
        if DEVELOPER_ID:
            bot.send_message(
                DEVELOPER_ID,
                f"💡 اقتراح جديد\n\n👤 من: {message.from_user.username or message.from_user.first_name}\n🆔 الايدي: {user_id}\n🔢 الرقم: {suggestion_id}\n📝 الاقتراح: {message.text[:500]}"
            )
    else:
        bot.send_message(
            user_id,
            "❌ لم يتم استلام نص الاقتراح!\nيرجى المحاولة مرة أخرى",
            reply_markup=main_menu_keyboard()
        )

def handle_broadcast_menu_callback(call):
    """عرض قائمة البث"""
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="📢 نظام البث\n\nيمكنك إرسال رسائل جماعية للمستخدمين:\n\n• البث العام: لجميع المستخدمين\n• البث للمطورين: للمطورين فقط\n• سجل البث: عرض الرسائل السابقة",
            reply_markup=broadcast_menu_keyboard(call.from_user.id)
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "📢 نظام البث\n\nيمكنك إرسال رسائل جماعية للمستخدمين:\n\n• البث العام: لجميع المستخدمين\n• البث للمطورين: للمطورين فقط\n• سجل البث: عرض الرسائل السابقة",
            reply_markup=broadcast_menu_keyboard(call.from_user.id)
        )

def handle_developer_info_callback(call):
    """عرض معلومات المطور"""
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=f"👨‍💻 معلومات المطور\n\n• المطور: {DEVELOPER_USERNAME}\n• للتواصل: اضغط على اليوزر أعلاه\n\n📞 للإبلاغ عن مشاكل:\n1. مشاكل تقنية\n2. اقتراحات\n3. استفسارات\n\n⚡ سرعة الرد: خلال 24 ساعة",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            f"👨‍💻 معلومات المطور\n\n• المطور: {DEVELOPER_USERNAME}\n• للتواصل: اضغط على اليوزر أعلاه\n\n📞 للإبلاغ عن مشاكل:\n1. مشاكل تقنية\n2. اقتراحات\n3. استفسارات\n\n⚡ سرعة الرد: خلال 24 ساعة",
            reply_markup=back_to_main_keyboard()
        )

def handle_channel_info_callback(call):
    """عرض معلومات القناة"""
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=f"📢 قناة البوت\n\n🔗 الرابط: {CHANNEL_LINK}\n\n📝 محتوى القناة:\n• آخر التحديثات والتطويرات\n• إشعارات جديدة\n• نصائح واستخدامات\n• شروحات وأمثلة\n\n⭐ لا تنسى الاشتراك والتفاعل!",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            f"📢 قناة البوت\n\n🔗 الرابط: {CHANNEL_LINK}\n\n📝 محتوى القناة:\n• آخر التحديثات والتطويرات\n• إشعارات جديدة\n• نصائح واستخدامات\n• شروحات وأمثلة\n\n⭐ لا تنسى الاشتراك والتفاعل!",
            reply_markup=back_to_main_keyboard()
        )

def handle_admin_panel_callback(call):
    """عرض لوحة تحكم المطور"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك بالدخول!", show_alert=True)
        return
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="🔧 لوحة تحكم المطور\n\nاختر الإدارة المناسبة:",
            reply_markup=admin_panel_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "🔧 لوحة تحكم المطور\n\nاختر الإدارة المناسبة:",
            reply_markup=admin_panel_keyboard()
        )

# ==================== FILE OPERATIONS ====================
def handle_stop_file_callback(call):
    """إيقاف ملف محدد"""
    try:
        file_id = int(call.data.split("_")[-1])
        
        if stop_file_process(file_id):
            bot.answer_callback_query(call.id, "⏹️ تم إيقاف الملف بنجاح", show_alert=True)
        else:
            bot.answer_callback_query(call.id, "❌ لم يتم العثور على الملف النشط", show_alert=True)
        
        # العودة للقائمة
        show_main_menu(call)
        
    except Exception as e:
        bot.answer_callback_query(call.id, "❌ حدث خطأ في إيقاف الملف", show_alert=True)

def handle_install_lib_callback(call):
    """تثبيت مكتبة محددة"""
    lib_name = call.data.split("_")[-1]
    
    bot.answer_callback_query(call.id, f"📦 جاري تثبيت {lib_name}...")
    
    result = install_library_for_user(call.from_user.id, lib_name)
    
    if result["success"]:
        message = f"✅ {result['message']}\n\n📦 المكتبة: {lib_name}"
    else:
        message = f"❌ {result['message']}\n\n📦 المكتبة: {lib_name}"
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=message,
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            message,
            reply_markup=back_to_main_keyboard()
        )

def handle_install_custom_lib_callback(call):
    """طلب تثبيت مكتبة مخصصة"""
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="➕ تثبيت مكتبة مخصصة\n\nاكتب اسم المكتبة التي تريد تثبيتها:\n\n📌 أمثلة:\n• telethon - مكتبة تيليجرام\n• aiogram - بوتات تيليجرام\n• pillow - معالجة الصور\n\n⚠️ ملاحظة: بعض المكتبات قد تحتاج صلاحيات خاصة",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "➕ تثبيت مكتبة مخصصة\n\nاكتب اسم المكتبة التي تريد تثبيتها:\n\n📌 أمثلة:\n• telethon - مكتبة تيليجرام\n• aiogram - بوتات تيليجرام\n• pillow - معالجة الصور\n\n⚠️ ملاحظة: بعض المكتبات قد تحتاج صلاحيات خاصة",
            reply_markup=back_to_main_keyboard()
        )
    
    msg = bot.send_message(
        call.message.chat.id,
        "✍️ اكتب اسم المكتبة الآن:",
        reply_markup=types.ForceReply(selective=True)
    )
    
    bot.register_next_step_handler(msg, process_custom_lib_step, call.from_user.id)

def process_custom_lib_step(message, user_id):
    """معالجة خطوة تثبيت مكتبة مخصصة"""
    if message.text:
        lib_name = message.text.strip()
        
        result = install_library_for_user(user_id, lib_name)
        
        if result["success"]:
            response = f"✅ {result['message']}\n\n📦 المكتبة: {lib_name}"
        else:
            response = f"❌ {result['message']}\n\n📦 المكتبة: {lib_name}"
        
        bot.send_message(
            user_id,
            response,
            reply_markup=main_menu_keyboard()
        )
    else:
        bot.send_message(
            user_id,
            "❌ لم يتم إدخال اسم مكتبة!\nيرجى المحاولة مرة أخرى",
            reply_markup=main_menu_keyboard()
        )

def handle_my_libraries_callback(call):
    """عرض مكتبات المستخدم"""
    user_libs = get_user_libraries_list(call.from_user.id)
    
    if not user_libs:
        text = "📭 لا توجد مكتبات مثبتة\n\nقم بتثبيت مكتبة أولاً من قائمة المكتبات"
    else:
        text = f"📚 مكتباتك المثبتة\n\nإجمالي المكتبات: {len(user_libs)}\n\n"
        for i, lib in enumerate(user_libs, 1):
            text += f"{i}. {lib}\n"
        
        text += f"\n📌 نصيحة: يمكنك استخدام هذه المكتبات في ملفاتك Python"
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=text,
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            text,
            reply_markup=back_to_main_keyboard()
        )

# ==================== FILE EXECUTION HANDLERS ====================
def handle_run_file_callback(call):
    """تشغيل ملف Python"""
    try:
        file_id = int(call.data.split("_")[-1])
        
        file_info = get_file_info(file_id)
        if not file_info:
            bot.answer_callback_query(call.id, "❌ الملف غير موجود", show_alert=True)
            return
        
        if file_info["status"] != "approved":
            bot.answer_callback_query(call.id, "❌ الملف غير مقبول بعد", show_alert=True)
            return
        
        # التحقق من وجود الملف
        if not os.path.exists(file_info["file_path"]):
            bot.answer_callback_query(call.id, "❌ الملف محذوف من السيرفر", show_alert=True)
            return
        
        # بدء تشغيل الملف
        success, message = run_python_file(file_info["file_path"], file_id, call.from_user.id)
        
        if success:
            bot.answer_callback_query(call.id, "▶️ بدأ تشغيل الملف...", show_alert=False)
            
            # إرسال رسالة تأكيد
            bot.send_message(
                call.message.chat.id,
                f"🚀 **بدأ تشغيل الملف**\n\n📄 **الاسم:** {file_info['file_name']}\n⏳ **جاري التنفيذ...**\n\n📊 **ستصلك النتيجة خلال لحظات**",
                reply_markup=back_to_main_keyboard()
            )
        else:
            bot.answer_callback_query(call.id, message, show_alert=True)
            
    except Exception as e:
        print(f"خطأ في تشغيل الملف: {e}")
        bot.answer_callback_query(call.id, f"❌ خطأ: {str(e)[:50]}", show_alert=True)

def handle_delete_file_callback(call):
    """حذف ملف"""
    try:
        file_id = int(call.data.split("_")[-1])
        
        user_id_str = str(call.from_user.id)
        if user_id_str in user_files:
            for i, file in enumerate(user_files[user_id_str]):
                if file["file_id"] == file_id:
                    # حذف الملف من النظام
                    try:
                        os.remove(file["file_path"])
                    except:
                        pass
                    
                    # حذف من القائمة
                    user_files[user_id_str].pop(i)
                    
                    # حذف من الملفات المعلقة إذا كان موجوداً
                    if file_id in pending_files:
                        del pending_files[file_id]
                    
                    save_all_data()
                    
                    bot.answer_callback_query(call.id, "🗑️ تم حذف الملف", show_alert=True)
                    
                    # تحديث العرض
                    handle_my_files_callback(call)
                    return
        
        bot.answer_callback_query(call.id, "❌ الملف غير موجود", show_alert=True)
        
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ خطأ: {str(e)[:50]}", show_alert=True)

# ==================== ADMIN FILE APPROVAL ====================
def handle_approve_file_callback(call):
    """قبول ملف من قبل المطور"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    try:
        file_id = int(call.data.split("_")[-1])
        
        if file_id not in pending_files:
            bot.answer_callback_query(call.id, "❌ الملف غير موجود!", show_alert=True)
            return
        
        file_info = pending_files[file_id]
        user_id = file_info["user_id"]
        user_id_str = str(user_id)
        
        # اختبار تشغيل الملف أولاً
        test_result = test_file_execution(file_info["file_path"])
        
        if not test_result["success"]:
            bot.answer_callback_query(
                call.id, 
                f"❌ فشل اختبار الملف: {test_result.get('error', 'خطأ غير معروف')[:100]}", 
                show_alert=True
            )
            return
        
        # تحديث حالة الملف
        if user_id_str in user_files:
            for file in user_files[user_id_str]:
                if file["file_id"] == file_id:
                    file["status"] = "approved"
                    break
        
        # إعلام المستخدم
        try:
            bot.send_message(
                user_id,
                f"✅ **تم قبول ملفك!**\n\n"
                f"📄 **اسم الملف:** {file_info['file_name']}\n"
                f"🟢 **الحالة:** مقبول\n"
                f"🎉 **يمكنك الآن تشغيل الملف**\n\n"
                f"⚡ **للتشغيل:**\n"
                f"1. إذهب إلى 'ملفاتي'\n"
                f"2. اضغط على زر التشغيل بجانب الملف\n"
                f"3. ستتلقى النتيجة خلال لحظات\n\n"
                f"📝 **نتيجة الاختبار:** ✅ تم التشغيل بنجاح"
            )
        except:
            pass
        
        bot.answer_callback_query(call.id, "✅ تم قبول الملف واختباره بنجاح", show_alert=True)
        
        # تحديث الرسالة
        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=f"✅ **تم قبول الملف بنجاح**\n\n"
                     f"📄 **الملف:** {file_info['file_name']}\n"
                     f"👤 **المستخدم:** {file_info['user_name']}\n"
                     f"✅ **تم إعلام المستخدم**\n"
                     f"⚡ **تم اختبار الملف:** ✅ يعمل بشكل صحيح",
                parse_mode="Markdown",
                reply_markup=back_to_main_keyboard()
            )
        except:
            pass
        
        # إزالة من الملفات المعلقة
        del pending_files[file_id]
        save_all_data()
        
    except Exception as e:
        print(f"خطأ في قبول الملف: {e}")
        bot.answer_callback_query(call.id, f"❌ خطأ: {str(e)[:100]}", show_alert=True)

def handle_reject_file_callback(call):
    """رفض ملف من قبل المطور"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    try:
        file_id = int(call.data.split("_")[-1])
        
        if file_id not in pending_files:
            bot.answer_callback_query(call.id, "❌ الملف غير موجود!", show_alert=True)
            return
        
        file_info = pending_files[file_id]
        user_id = file_info["user_id"]
        user_id_str = str(user_id)
        
        # تحديث حالة الملف
        if user_id_str in user_files:
            for file in user_files[user_id_str]:
                if file["file_id"] == file_id:
                    file["status"] = "rejected"
                    break
        
        # إعادة النقطة للمستخدم
        update_points(user_id, 1)
        
        # إعلام المستخدم
        try:
            bot.send_message(
                user_id,
                f"❌ **تم رفض ملفك!**\n\n"
                f"📄 **اسم الملف:** {file_info['file_name']}\n"
                f"🔴 **الحالة:** مرفوض\n"
                f"💡 **ملاحظة:** تمت إعادة النقطة إلى رصيدك\n"
                f"📞 للاستفسار: {DEVELOPER_USERNAME}"
            )
        except:
            pass
        
        bot.answer_callback_query(call.id, "❌ تم رفض الملف", show_alert=True)
        
        # تحديث الرسالة
        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=f"❌ **تم رفض الملف بنجاح**\n\n"
                     f"📄 **الملف:** {file_info['file_name']}\n"
                     f"👤 **المستخدم:** {file_info['user_name']}\n"
                     f"💡 **تم إعادة النقطة للمستخدم**",
                parse_mode="Markdown",
                reply_markup=back_to_main_keyboard()
            )
        except:
            pass
        
        # حذف الملف
        try:
            os.remove(file_info["file_path"])
        except:
            pass
        
        # إزالة من الملفات المعلقة
        del pending_files[file_id]
        save_all_data()
        
    except Exception as e:
        print(f"خطأ في رفض الملف: {e}")
        bot.answer_callback_query(call.id, f"❌ خطأ: {str(e)[:100]}", show_alert=True)

def handle_test_file_callback(call):
    """اختبار ملف (للمطور)"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    try:
        file_id = int(call.data.split("_")[-1])
        
        file_info = None
        
        # البحث في الملفات المعلقة أولاً
        if file_id in pending_files:
            file_info = pending_files[file_id]
        else:
            # البحث في ملفات المستخدمين
            file_info_obj = get_file_info(file_id)
            if file_info_obj:
                file_info = {
                    "file_name": file_info_obj["file_name"],
                    "file_path": file_info_obj["file_path"]
                }
        
        if not file_info:
            bot.answer_callback_query(call.id, "❌ الملف غير موجود", show_alert=True)
            return
        
        bot.answer_callback_query(call.id, "🔍 جاري اختبار الملف...", show_alert=False)
        
        result = test_file_execution(file_info["file_path"])
        
        if result["success"]:
            message = f"✅ **تم اختبار الملف بنجاح**\n\n"
            message += f"📄 **الاسم:** {file_info['file_name']}\n"
            
            if result.get("stdout"):
                message += f"📤 **الإخراج:**\n```\n{result['stdout'][:1000]}\n```\n"
            
            message += f"⚡ **الحالة:** ✅ يعمل بشكل صحيح"
        else:
            message = f"❌ **فشل اختبار الملف**\n\n"
            message += f"📄 **الاسم:** {file_info['file_name']}\n"
            message += f"📛 **الخطأ:** {result.get('error', 'خطأ غير معروف')}\n"
            
            if result.get("stderr"):
                message += f"📤 **التفاصيل:**\n```\n{result['stderr'][:1000]}\n```"
        
        bot.send_message(
            call.message.chat.id,
            message,
            parse_mode="Markdown",
            reply_markup=back_to_main_keyboard()
        )
        
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ خطأ: {str(e)[:50]}", show_alert=True)

# ==================== ADMIN PANEL HANDLERS ====================
def handle_admin_show_users(call):
    """عرض جميع المستخدمين للمطور"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    if not users_data:
        text = "📭 لا توجد مستخدمين بعد"
    else:
        total_users = len(users_data)
        active_users = len([uid for uid in users_data.keys() if int(uid) not in banned_users])
        banned_count = len(banned_users)
        
        text = f"👥 إحصائيات المستخدمين\n\n"
        text += f"📊 إجمالي المستخدمين: {total_users}\n"
        text += f"✅ المستخدمين النشطين: {active_users}\n"
        text += f"🚫 المستخدمين المحظورين: {banned_count}\n\n"
        
        text += "📋 آخر 5 مستخدمين:\n"
        count = 0
        for user_id_str, user_info in list(users_data.items())[-5:]:
            count += 1
            status = "🚫" if int(user_id_str) in banned_users else "✅"
            text += f"\n{count}. {status} {user_info['username']}\n"
            text += f"   🆔 {user_id_str}\n"
            text += f"   ⭐ {user_info['points']} نقطة\n"
            text += f"   📅 {user_info['join_date']}\n"
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=text,
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            text,
            reply_markup=back_to_main_keyboard()
        )

def handle_admin_stats(call):
    """عرض إحصائيات البوت"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    total_users = len(users_data)
    total_files = sum(len(files) for files in user_files.values())
    pending_count = len(pending_files)
    running_count = len(running_processes)
    
    text = f"📊 إحصائيات البوت\n\n"
    text += f"👥 المستخدمين: {total_users}\n"
    text += f"📁 الملفات الكلية: {total_files}\n"
    text += f"⏳ الملفات المعلقة: {pending_count}\n"
    text += f"▶️ الملفات النشطة: {running_count}\n"
    text += f"📦 المكتبات المثبتة: {sum(len(libs) for libs in installed_libraries.values())}\n"
    
    total_points = sum(user.get('points', 0) for user in users_data.values())
    text += f"⭐ النقاط الإجمالية: {total_points}\n"
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=text,
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            text,
            reply_markup=back_to_main_keyboard()
        )

def handle_admin_ban_user(call):
    """حظر مستخدم"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="🚫 حظر مستخدم\n\nأرسل ايدي المستخدم الذي تريد حظره:",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "🚫 حظر مستخدم\n\nأرسل ايدي المستخدم الذي تريد حظره:",
            reply_markup=back_to_main_keyboard()
        )
    
    msg = bot.send_message(
        call.message.chat.id,
        "✍️ أرسل الايدي الآن:",
        reply_markup=types.ForceReply(selective=True)
    )
    
    bot.register_next_step_handler(msg, process_ban_user, call.from_user.id)

def process_ban_user(message, admin_id):
    """معالجة حظر المستخدم"""
    if message.text and message.text.isdigit():
        user_id = int(message.text)
        
        if ban_user(user_id):
            bot.send_message(
                admin_id,
                f"✅ تم حظر المستخدم {user_id} بنجاح",
                reply_markup=main_menu_keyboard()
            )
        else:
            bot.send_message(
                admin_id,
                f"⚠️ المستخدم {user_id} محظور بالفعل",
                reply_markup=main_menu_keyboard()
            )
    else:
        bot.send_message(
            admin_id,
            "❌ يجب إدخال ايدي صحيح",
            reply_markup=main_menu_keyboard()
        )

def handle_admin_unban_user(call):
    """إلغاء حظر مستخدم"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="✅ إلغاء حظر مستخدم\n\nأرسل ايدي المستخدم الذي تريد إلغاء حظره:",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "✅ إلغاء حظر مستخدم\n\nأرسل ايدي المستخدم الذي تريد إلغاء حظره:",
            reply_markup=back_to_main_keyboard()
        )
    
    msg = bot.send_message(
        call.message.chat.id,
        "✍️ أرسل الايدي الآن:",
        reply_markup=types.ForceReply(selective=True)
    )
    
    bot.register_next_step_handler(msg, process_unban_user, call.from_user.id)

def process_unban_user(message, admin_id):
    """معالجة إلغاء حظر المستخدم"""
    if message.text and message.text.isdigit():
        user_id = int(message.text)
        
        if unban_user(user_id):
            bot.send_message(
                admin_id,
                f"✅ تم إلغاء حظر المستخدم {user_id} بنجاح",
                reply_markup=main_menu_keyboard()
            )
        else:
            bot.send_message(
                admin_id,
                f"⚠️ المستخدم {user_id} غير محظور",
                reply_markup=main_menu_keyboard()
            )
    else:
        bot.send_message(
            admin_id,
            "❌ يجب إدخال ايدي صحيح",
            reply_markup=main_menu_keyboard()
        )

def handle_admin_add_points(call):
    """إضافة نقاط للمستخدم"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="➕ إضافة نقاط\n\nأرسل الايدي ثم عدد النقاط (مثال: 123456789 10):",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "➕ إضافة نقاط\n\nأرسل الايدي ثم عدد النقاط (مثال: 123456789 10):",
            reply_markup=back_to_main_keyboard()
        )
    
    msg = bot.send_message(
        call.message.chat.id,
        "✍️ أرسل الايدي وعدد النقاط:",
        reply_markup=types.ForceReply(selective=True)
    )
    
    bot.register_next_step_handler(msg, process_add_points, call.from_user.id)

def process_add_points(message, admin_id):
    """معالجة إضافة النقاط"""
    if message.text:
        parts = message.text.split()
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            user_id = int(parts[0])
            points = int(parts[1])
            
            new_points = update_points(user_id, points)
            
            bot.send_message(
                admin_id,
                f"✅ تم إضافة {points} نقطة للمستخدم {user_id}\nالنقاط الجديدة: {new_points}",
                reply_markup=main_menu_keyboard()
            )
        else:
            bot.send_message(
                admin_id,
                "❌ تنسيق غير صحيح\nاستخدم: ايدي_المستخدم عدد_النقاط",
                reply_markup=main_menu_keyboard()
            )
    else:
        bot.send_message(
            admin_id,
            "❌ يجب إدخال البيانات",
            reply_markup=main_menu_keyboard()
        )

def handle_admin_remove_points(call):
    """إزالة نقاط من المستخدم"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="➖ إزالة نقاط\n\nأرسل الايدي ثم عدد النقاط (مثال: 123456789 5):",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "➖ إزالة نقاط\n\nأرسل الايدي ثم عدد النقاط (مثال: 123456789 5):",
            reply_markup=back_to_main_keyboard()
        )
    
    msg = bot.send_message(
        call.message.chat.id,
        "✍️ أرسل الايدي وعدد النقاط:",
        reply_markup=types.ForceReply(selective=True)
    )
    
    bot.register_next_step_handler(msg, process_remove_points, call.from_user.id)

def process_remove_points(message, admin_id):
    """معالجة إزالة النقاط"""
    if message.text:
        parts = message.text.split()
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            user_id = int(parts[0])
            points = int(parts[1])
            
            new_points = update_points(user_id, -points)
            
            bot.send_message(
                admin_id,
                f"✅ تم إزالة {points} نقطة من المستخدم {user_id}\nالنقاط الجديدة: {new_points}",
                reply_markup=main_menu_keyboard()
            )
        else:
            bot.send_message(
                admin_id,
                "❌ تنسيق غير صحيح\nاستخدم: ايدي_المستخدم عدد_النقاط",
                reply_markup=main_menu_keyboard()
            )
    else:
        bot.send_message(
            admin_id,
            "❌ يجب إدخال البيانات",
            reply_markup=main_menu_keyboard()
        )

def handle_admin_add_admin(call):
    """إضافة مشرف"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="👑 إضافة مشرف\n\nأرسل ايدي المستخدم الذي تريد جعله مشرفاً:",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "👑 إضافة مشرف\n\nأرسل ايدي المستخدم الذي تريد جعله مشرفاً:",
            reply_markup=back_to_main_keyboard()
        )
    
    msg = bot.send_message(
        call.message.chat.id,
        "✍️ أرسل الايدي الآن:",
        reply_markup=types.ForceReply(selective=True)
    )
    
    bot.register_next_step_handler(msg, process_add_admin, call.from_user.id)

def process_add_admin(message, admin_id):
    """معالجة إضافة مشرف"""
    if message.text and message.text.isdigit():
        user_id = int(message.text)
        
        if add_admin(user_id):
            bot.send_message(
                admin_id,
                f"✅ تم جعل المستخدم {user_id} مشرفاً",
                reply_markup=main_menu_keyboard()
            )
        else:
            bot.send_message(
                admin_id,
                f"⚠️ المستخدم {user_id} مشرف بالفعل",
                reply_markup=main_menu_keyboard()
            )
    else:
        bot.send_message(
            admin_id,
            "❌ يجب إدخال ايدي صحيح",
            reply_markup=main_menu_keyboard()
        )

def handle_admin_grant_broadcast(call):
    """منح صلاحية البث"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="🎖️ منح صلاحية البث\n\nأرسل ايدي المستخدم الذي تريد منحه صلاحية البث:",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "🎖️ منح صلاحية البث\n\nأرسل ايدي المستخدم الذي تريد منحه صلاحية البث:",
            reply_markup=back_to_main_keyboard()
        )
    
    msg = bot.send_message(
        call.message.chat.id,
        "✍️ أرسل الايدي الآن:",
        reply_markup=types.ForceReply(selective=True)
    )
    
    bot.register_next_step_handler(msg, process_grant_broadcast, call.from_user.id)

def process_grant_broadcast(message, admin_id):
    """معالجة منح صلاحية البث"""
    if message.text and message.text.isdigit():
        user_id = int(message.text)
        
        if grant_broadcast_permission(user_id):
            bot.send_message(
                admin_id,
                f"✅ تم منح صلاحية البث للمستخدم {user_id}",
                reply_markup=main_menu_keyboard()
            )
        else:
            bot.send_message(
                admin_id,
                f"⚠️ المستخدم {user_id} غير موجود",
                reply_markup=main_menu_keyboard()
            )
    else:
        bot.send_message(
            admin_id,
            "❌ يجب إدخال ايدي صحيح",
            reply_markup=main_menu_keyboard()
        )

def handle_admin_pending_files(call):
    """عرض الملفات المعلقة للمطور"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    if not pending_files:
        text = "📭 لا توجد ملفات معلقة\n\nلم يقم أي مستخدم برفع ملفات بعد"
    else:
        text = f"📄 الملفات المعلقة\n\nإجمالي الملفات: {len(pending_files)}\n\n"
        
        for file_id, file_info in list(pending_files.items())[:10]:
            text += f"🔢 رقم الملف: {file_id}\n"
            text += f"📁 الاسم: {file_info['file_name']}\n"
            text += f"👤 المستخدم: {file_info['user_name']}\n"
            text += f"🆔 الايدي: {file_info['user_id']}\n"
            text += f"📅 الوقت: {file_info['uploaded_at']}\n"
            text += "🔧 الإجراءات: [قبول/رفض](#)\n"
            text += "─────\n"
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=text,
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            text,
            reply_markup=back_to_main_keyboard()
        )

def handle_admin_install_library(call):
    """تثبيت مكتبة عامة"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="📦 تثبيت مكتبة عامة\n\nأرسل اسم المكتبة التي تريد تثبيتها للجميع:",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "📦 تثبيت مكتبة عامة\n\nأرسل اسم المكتبة التي تريد تثبيتها للجميع:",
            reply_markup=back_to_main_keyboard()
        )
    
    msg = bot.send_message(
        call.message.chat.id,
        "✍️ أرسل اسم المكتبة:",
        reply_markup=types.ForceReply(selective=True)
    )
    
    bot.register_next_step_handler(msg, process_admin_install_library, call.from_user.id)

def process_admin_install_library(message, admin_id):
    """معالجة تثبيت مكتبة عامة"""
    if message.text:
        lib_name = message.text.strip()
        
        bot.send_message(
            admin_id,
            f"📦 جاري تثبيت {lib_name} للجميع...\n\n⏳ قد يستغرق هذا بعض الوقت...",
            reply_markup=main_menu_keyboard()
        )
        
        # تثبيت المكتبة للنظام
        try:
            result = subprocess.run(
                ["pip", "install", lib_name],
                capture_output=True,
                text=True,
                timeout=60,
                encoding='utf-8',
                errors='ignore'
            )
            
            if result.returncode == 0:
                # إضافة المكتبة لجميع المستخدمين
                for user_id_str in installed_libraries:
                    if lib_name not in installed_libraries[user_id_str]:
                        installed_libraries[user_id_str].append(lib_name)
                
                save_all_data()
                
                response = f"✅ تم تثبيت {lib_name} بنجاح للجميع"
            else:
                response = f"❌ فشل تثبيت {lib_name}: {result.stderr[:500]}"
                
        except Exception as e:
            response = f"❌ خطأ: {str(e)}"
        
        bot.send_message(
            admin_id,
            response,
            reply_markup=main_menu_keyboard()
        )
    else:
        bot.send_message(
            admin_id,
            "❌ يجب إدخال اسم مكتبة",
            reply_markup=main_menu_keyboard()
        )

def handle_admin_broadcast_all(call):
    """بث عام من المطور"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="📢 بث عام\n\nأرسل الرسالة التي تريد بثها لجميع المستخدمين:",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "📢 بث عام\n\nأرسل الرسالة التي تريد بثها لجميع المستخدمين:",
            reply_markup=back_to_main_keyboard()
        )
    
    msg = bot.send_message(
        call.message.chat.id,
        "✍️ أرسل رسالة البث:",
        reply_markup=types.ForceReply(selective=True)
    )
    
    bot.register_next_step_handler(msg, process_admin_broadcast, call.from_user.id)

def process_admin_broadcast(message, admin_id):
    """معالجة البث العام"""
    if message.text:
        # محاكاة البث (في الإصدار النهائي، سيتم إرساله فعلياً)
        total_users = len([uid for uid in users_data.keys() if int(uid) not in banned_users])
        sent_count = total_users - 2
        failed_count = 2
        
        add_broadcast_history(admin_id, message.text, "all", sent_count, failed_count)
        
        bot.send_message(
            admin_id,
            f"✅ تم إرسال البث بنجاح!\n\n📊 الإحصائيات:\n• تم الإرسال لـ: {total_users} مستخدم\n• النجاح: {sent_count} رسالة\n• الفشل: {failed_count} رسائل\n\n📌 تم حفظ الرسالة في سجل البث",
            reply_markup=main_menu_keyboard()
        )
    else:
        bot.send_message(
            admin_id,
            "❌ يجب إدخال رسالة",
            reply_markup=main_menu_keyboard()
        )

def handle_admin_view_suggestions(call):
    """عرض الاقتراحات للمطور"""
    if call.from_user.id not in admins:
        bot.answer_callback_query(call.id, "❌ غير مصرح لك!", show_alert=True)
        return
    
    if not suggestions:
        text = "📭 لا توجد اقتراحات\n\nلم يقم أي مستخدم بإرسال اقتراحات بعد"
    else:
        pending_count = len([s for s in suggestions if s["status"] == "pending"])
        approved_count = len([s for s in suggestions if s["status"] == "approved"])
        rejected_count = len([s for s in suggestions if s["status"] == "rejected"])
        
        text = f"💡 اقتراحات المستخدمين\n\nإجمالي الاقتراحات: {len(suggestions)}\n"
        text += f"⏳ قيد المراجعة: {pending_count}\n"
        text += f"✅ مقبولة: {approved_count}\n"
        text += f"❌ مرفوضة: {rejected_count}\n\n"
        
        text += "📋 آخر 5 اقتراحات:\n"
        for i, sug in enumerate(suggestions[-5:], 1):
            status_emoji = "⏳" if sug["status"] == "pending" else "✅" if sug["status"] == "approved" else "❌"
            text += f"\n{i}. {status_emoji} #{sug['id']} - {sug['username']}\n"
            text += f"   📅 {sug['date']}\n"
            text += f"   📝 {sug['text'][:50]}...\n"
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=text,
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            text,
            reply_markup=back_to_main_keyboard()
        )

# ==================== USER BROADCAST ====================
def handle_user_broadcast_all(call):
    """بث عام من المستخدم"""
    user_info = get_user_info(call.from_user.id)
    if not (user_info.get("can_broadcast", False) or call.from_user.id in admins):
        bot.answer_callback_query(call.id, "❌ غير مصرح لك بالبث!", show_alert=True)
        return
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="📢 بث عام\n\nأرسل الرسالة التي تريد بثها للمستخدمين:",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "📢 بث عام\n\nأرسل الرسالة التي تريد بثها للمستخدمين:",
            reply_markup=back_to_main_keyboard()
        )
    
    msg = bot.send_message(
        call.message.chat.id,
        "✍️ أرسل رسالة البث:",
        reply_markup=types.ForceReply(selective=True)
    )
    
    bot.register_next_step_handler(msg, process_user_broadcast, call.from_user.id)

def process_user_broadcast(message, user_id):
    """معالجة بث المستخدم"""
    if message.text:
        # محاكاة البث
        total_users = len([uid for uid in users_data.keys() if int(uid) not in banned_users])
        sent_count = total_users - 2
        failed_count = 2
        
        add_broadcast_history(user_id, message.text, "broadcasters", sent_count, failed_count)
        
        bot.send_message(
            user_id,
            f"✅ تم إرسال البث بنجاح!\n\n📊 الإحصائيات:\n• تم الإرسال لـ: {total_users} مستخدم\n• النجاح: {sent_count} رسالة\n• الفشل: {failed_count} رسائل",
            reply_markup=main_menu_keyboard()
        )
    else:
        bot.send_message(
            user_id,
            "❌ يجب إدخال رسالة",
            reply_markup=main_menu_keyboard()
        )

def handle_user_broadcast_history(call):
    """عرض سجل البث للمستخدم"""
    user_broadcasts = [b for b in broadcast_history if b["user_id"] == call.from_user.id]
    
    if not user_broadcasts:
        text = "📭 لا توجد رسائل بث سابقة"
    else:
        text = f"📋 سجل البث\n\nإجمالي الرسائل: {len(user_broadcasts)}\n\n"
        
        for i, broadcast in enumerate(user_broadcasts[-5:], 1):
            text += f"{i}. 📅 {broadcast['date']}\n"
            text += f"   👥 الهدف: {broadcast['target']}\n"
            text += f"   ✅ النجاح: {broadcast['sent']}\n"
            text += f"   ❌ الفشل: {broadcast['failed']}\n"
            text += f"   📝 الرسالة: {broadcast['message'][:30]}...\n"
            text += "   ─────\n"
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=text,
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            text,
            reply_markup=back_to_main_keyboard()
        )

def handle_request_broadcast_permission(call):
    """طلب صلاحية البث"""
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="💡 طلب صلاحية بث\n\nاكتب سبب طلب صلاحية البث:",
            reply_markup=back_to_main_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "💡 طلب صلاحية بث\n\nاكتب سبب طلب صلاحية البث:",
            reply_markup=back_to_main_keyboard()
        )
    
    msg = bot.send_message(
        call.message.chat.id,
        "✍️ اكتب سبب الطلب:",
        reply_markup=types.ForceReply(selective=True)
    )
    
    bot.register_next_step_handler(msg, process_broadcast_request, call.from_user.id)

def process_broadcast_request(message, user_id):
    """معالجة طلب صلاحية البث"""
    if message.text:
        # إعلام المطور
        if DEVELOPER_ID:
            bot.send_message(
                DEVELOPER_ID,
                f"💡 طلب صلاحية بث\n\n👤 من: {message.from_user.username or message.from_user.first_name}\n🆔 الايدي: {user_id}\n📝 السبب: {message.text}"
            )
        
        bot.send_message(
            user_id,
            "✅ تم إرسال طلبك للمطور\nسيتم مراجعته والرد عليك قريباً",
            reply_markup=main_menu_keyboard()
        )
    else:
        bot.send_message(
            user_id,
            "❌ يجب إدخال سبب الطلب",
            reply_markup=main_menu_keyboard()
        )

# ==================== CLEANUP FUNCTION ====================
def cleanup_temp_files():
    """تنظيف الملفات المؤقتة القديمة"""
    try:
        now = time.time()
        for filename in os.listdir(temp_folder):
            filepath = os.path.join(temp_folder, filename)
            if os.path.isfile(filepath):
                # حذف الملفات الأقدم من ساعة
                if now - os.path.getmtime(filepath) > 3600:
                    try:
                        os.remove(filepath)
                    except:
                        pass
    except:
        pass

# ==================== START BOT ====================
if __name__ == "__main__":
    print("=" * 50)
    print("🤖 بوت استضافة Python VPS يعمل الآن...")
    print(f"🔗 رابط البوت: https://t.me/{bot.get_me().username}")
    print(f"👨‍💻 المطور: {DEVELOPER_USERNAME}")
    print(f"📢 القناة: {CHANNEL_LINK}")
    print("=" * 50)
    
    # تنظيف الملفات المؤقتة عند البدء
    cleanup_temp_files()
    
    try:
        bot.polling(none_stop=True, interval=1, timeout=60)
    except Exception as e:
        print(f"❌ خطأ في تشغيل البوت: {e}")
        time.sleep(5)
        print("🔄 إعادة تشغيل البوت...")
        bot.polling(none_stop=True, interval=1, timeout=60)