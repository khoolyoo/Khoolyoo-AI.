import json
import os
import threading
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

# On Android urllib has no system CA store; point OpenSSL at certifi's bundle.
try:
    import certifi
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
except Exception:
    pass

from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.properties import StringProperty, ListProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex

BASE_URL = "https://freemodel.in/v1"

KV = r"""
<ChatBubble>:
    orientation: "vertical"
    size_hint_y: None
    height: self.minimum_height
    padding: dp(12)
    spacing: dp(4)
    canvas.before:
        Color:
            rgba: (0.20, 0.17, 0.32, 1) if root.role == "user" else (0.10, 0.11, 0.16, 1)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]
    Label:
        text: root.caption
        color: (0.72, 0.70, 0.82, 1)
        font_size: "11sp"
        size_hint_y: None
        height: self.texture_size[1]
        halign: "right"
        text_size: self.width, None
    Label:
        text: root.body
        color: (0.96, 0.96, 0.99, 1)
        font_size: "15sp"
        size_hint_y: None
        height: self.texture_size[1] + dp(4)
        halign: "right"
        valign: "middle"
        text_size: self.width, None

BoxLayout:
    orientation: "vertical"
    padding: dp(12)
    spacing: dp(9)
    canvas.before:
        Color:
            rgba: (0.045, 0.05, 0.075, 1)
        Rectangle:
            pos: self.pos
            size: self.size
    BoxLayout:
        size_hint_y: None
        height: dp(52)
        Label:
            text: "[b]Khoolyoo AI[/b]\n[size=11sp]FreeModel • Android[/size]"
            markup: True
            halign: "left"
            valign: "middle"
            text_size: self.size
        Button:
            text: "محادثة جديدة"
            size_hint_x: None
            width: dp(112)
            on_release: app.new_chat()
    BoxLayout:
        size_hint_y: None
        height: dp(48)
        spacing: dp(6)
        TextInput:
            id: api_key
            hint_text: "FreeModel API Key (fm_...)"
            password: True
            multiline: False
            size_hint_x: 0.68
        Button:
            text: "اتصال"
            size_hint_x: 0.32
            on_release: app.connect_api(api_key.text)
    Label:
        id: status
        text: "أدخل مفتاح API ثم اضغط اتصال"
        size_hint_y: None
        height: dp(28)
        color: (0.68, 0.69, 0.76, 1)
        halign: "right"
        text_size: self.size
    BoxLayout:
        size_hint_y: None
        height: dp(48)
        Label:
            text: "الموديل"
            size_hint_x: None
            width: dp(65)
            halign: "right"
            text_size: self.size
        Spinner:
            id: model_spinner
            text: "لم يتم تحميل الموديلات"
            values: []
            size_hint_x: 1
    ScrollView:
        do_scroll_x: False
        bar_width: dp(4)
        GridLayout:
            id: chat_list
            cols: 1
            spacing: dp(9)
            size_hint_y: None
            height: self.minimum_height
            padding: dp(2)
    BoxLayout:
        size_hint_y: None
        height: dp(112)
        spacing: dp(7)
        TextInput:
            id: prompt
            hint_text: "اكتب رسالتك هنا..."
            multiline: True
            size_hint_x: 0.78
        Button:
            id: send_button
            text: "إرسال"
            size_hint_x: 0.22
            on_release: app.send_message()
"""

class ChatBubble(BoxLayout):
    role = StringProperty("assistant")
    caption = StringProperty("المساعد")
    body = StringProperty("")

class KhoolyooApp(App):
    title = "Khoolyoo AI"

    def build(self):
        self.messages = []
        self.api_key = ""
        self.models = []
        self.history_path = os.path.join(self.user_data_dir, "chat_history.json")
        self.root_widget = Builder.load_string(KV)
        self.add_bubble("assistant", "أهلاً! اتصل بـ FreeModel لتحميل الموديلات وابدأ المحادثة.")
        return self.root_widget

    def ui(self, callback, *args):
        Clock.schedule_once(lambda dt: callback(*args), 0)

    def set_status(self, value):
        self.root_widget.ids.status.text = value

    def add_bubble(self, role, body):
        caption = "أنت" if role == "user" else "الموديل"
        self.root_widget.ids.chat_list.add_widget(
            ChatBubble(role=role, caption=caption, body=str(body))
        )

    def connect_api(self, key):
        key = (key or "").strip()
        if not key.startswith("fm_"):
            self.set_status("المفتاح غير صحيح: يجب أن يبدأ بـ fm_")
            return
        self.api_key = key
        self.set_status("جارٍ الاتصال وتحميل الموديلات...")
        threading.Thread(target=self._load_models, daemon=True).start()

    def _request(self, path, method="GET", payload=None):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Authorization": "Bearer " + self.api_key}
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = Request(BASE_URL + path, data=data, headers=headers, method=method)
        with urlopen(req, timeout=90) as response:
            return json.loads(response.read().decode("utf-8"))

    def _load_models(self):
        try:
            result = self._request("/models")
            models = result.get("data", [])
            if not models:
                raise Exception("لم يرجع الخادم أي موديلات.")
            self.models = models
            names = [m.get("id", "") for m in models if m.get("id")]
            self.ui(self._models_loaded, names)
        except HTTPError as e:
            detail = e.read().decode("utf-8", "ignore")[:250]
            self.ui(self.set_status, "خطأ API " + str(e.code) + ": " + detail)
        except Exception as e:
            self.ui(self.set_status, "تعذر الاتصال: " + str(e))

    def _models_loaded(self, names):
        spinner = self.root_widget.ids.model_spinner
        spinner.values = names
        spinner.text = names[0] if names else "لا توجد موديلات"
        self.set_status("تم الاتصال. الموديلات المتاحة: " + str(len(names)))

    def send_message(self):
        text = self.root_widget.ids.prompt.text.strip()
        model = self.root_widget.ids.model_spinner.text
        if not self.api_key:
            self.set_status("اتصل بـ FreeModel أولاً.")
            return
        if not text:
            return
        if model in ("", "لم يتم تحميل الموديلات", "لا توجد موديلات"):
            self.set_status("اختر موديل أولاً.")
            return
        self.root_widget.ids.prompt.text = ""
        self.messages.append({"role": "user", "content": text})
        self.add_bubble("user", text)
        self.root_widget.ids.send_button.disabled = True
        self.set_status("الموديل يجهز الرد...")
        threading.Thread(target=self._send_worker, args=(model,), daemon=True).start()

    def _send_worker(self, model):
        try:
            result = self._request("/chat/completions", "POST", {
                "model": model,
                "messages": self.messages[-40:],
                "stream": False
            })
            answer = result.get("choices", [{}])[0].get("message", {}).get("content", "")
            if isinstance(answer, list):
                answer = "\n".join(str(x.get("text", x)) if isinstance(x, dict) else str(x) for x in answer)
            answer = str(answer or "(لم يرجع الموديل نصاً)")
            self.messages.append({"role": "assistant", "content": answer})
            self._save_history()
            self.ui(self._show_answer, answer)
        except HTTPError as e:
            detail = e.read().decode("utf-8", "ignore")[:300]
            self.ui(self._show_error, "خطأ API " + str(e.code) + ": " + detail)
        except (URLError, Exception) as e:
            self.ui(self._show_error, "حدث خطأ: " + str(e))

    def _show_answer(self, answer):
        self.add_bubble("assistant", answer)
        self.root_widget.ids.send_button.disabled = False
        self.set_status("جاهز")

    def _show_error(self, error):
        self.add_bubble("assistant", error)
        self.root_widget.ids.send_button.disabled = False
        self.set_status("تعذر إكمال الطلب")

    def _save_history(self):
        try:
            with open(self.history_path, "w", encoding="utf-8") as f:
                json.dump(self.messages, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def new_chat(self):
        self.messages = []
        self.root_widget.ids.chat_list.clear_widgets()
        self.add_bubble("assistant", "بدأت محادثة جديدة. اختر موديلك واكتب رسالتك.")

if __name__ == "__main__":
    KhoolyooApp().run()
