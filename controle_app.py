# controle_app.py
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.popup import Popup
from kivy.core.window import Window
import firebase_admin
from firebase_admin import credentials, db
import os

# 🔹 Caminho absoluto do arquivo JSON (para evitar erro de diretório)
caminho_cred = os.path.join(os.path.dirname(__file__), "serviceAccountKey.json")

# 🔹 Inicializa o Firebase apenas se ainda não estiver ativo
if not firebase_admin._apps:
    cred = credentials.Certificate(caminho_cred)
    firebase_admin.initialize_app(cred, {
        'databaseURL': 'https://controle-app-c67e0-default-rtdb.firebaseio.com/'
    })

# Funções do Firebase com tratamento de erro
def salvar_estoque_firebase():
    try:
        ref = db.reference('estoque')
        ref.set(estoque)
    except Exception as e:
        print("Erro ao salvar estoque:", e)

def salvar_vendas_firebase():
    try:
        ref = db.reference('vendas')
        ref.set(vendas)
    except Exception as e:
        print("Erro ao salvar vendas:", e)

def carregar_estoque_firebase():
    try:
        ref = db.reference('estoque')
        dados = ref.get()
        return dados if dados else {}
    except Exception as e:
        print("Erro ao carregar estoque:", e)
        return {}

def carregar_vendas_firebase():
    try:
        ref = db.reference('vendas')
        dados = ref.get()
        return dados if dados else []
    except Exception as e:
        print("Erro ao carregar vendas:", e)
        return []

estoque = carregar_estoque_firebase()
vendas = carregar_vendas_firebase()

Window.clearcolor = (0.93, 0.95, 0.99, 1)  # Fundo azul claro

class EstoqueApp(App):
    def build(self):
        self.root = BoxLayout(orientation="vertical", padding=30, spacing=20)

        # Título
        titulo = Label(
            text="Controle de Estoque",
            font_size=34,
            bold=True,
            color=(0.13, 0.22, 0.45, 1),
            size_hint_y=None,
            height=60
        )
        self.root.add_widget(titulo)

        # Campos de entrada
        input_box = BoxLayout(orientation="horizontal", spacing=18, size_hint_y=None, height=55)
        self.nome_input = TextInput(hint_text="Nome do produto", font_size=18, background_color=(0.98,0.98,1,1))
        self.qtd_input = TextInput(hint_text="Quantidade", input_filter="int", font_size=18, background_color=(0.98,0.98,1,1))
        self.preco_input = TextInput(hint_text="Preço", input_filter="float", font_size=18, background_color=(0.98,0.98,1,1))
        input_box.add_widget(self.nome_input)
        input_box.add_widget(self.qtd_input)
        input_box.add_widget(self.preco_input)
        self.root.add_widget(input_box)

        # Botões principais
        btn_box = BoxLayout(orientation="horizontal", spacing=18, size_hint_y=None, height=55)
        self.btn_cadastrar = Button(
            text="Cadastrar Produto",
            background_color=(0.18, 0.65, 0.45, 1),
            color=(1,1,1,1),
            font_size=18,
            on_press=self.cadastrar_produto
        )
        self.btn_relatorio = Button(
            text="Relatório de Vendas",
            background_color=(0.18, 0.38, 0.75, 1),
            color=(1,1,1,1),
            font_size=18,
            on_press=self.relatorio_vendas
        )
        btn_box.add_widget(self.btn_cadastrar)
        btn_box.add_widget(self.btn_relatorio)
        self.root.add_widget(btn_box)

        # Área do estoque
        self.root.add_widget(Label(text="Estoque:", font_size=22, color=(0.18,0.22,0.45,1), size_hint_y=None, height=40))

        self.estoque_layout = GridLayout(cols=1, spacing=12, size_hint_y=None)
        self.estoque_layout.bind(minimum_height=self.estoque_layout.setter("height"))
        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(self.estoque_layout)
        self.root.add_widget(scroll)

        self.atualizar_estoque()

        return self.root

    def cadastrar_produto(self, instance):
        nome = self.nome_input.text.strip().capitalize()
        if not nome or not self.qtd_input.text or not self.preco_input.text:
            self.mensagem("Preencha todos os campos!")
            return

        qtd = int(self.qtd_input.text)
        preco = float(self.preco_input.text)

        if qtd <= 0 or preco <= 0:
            self.mensagem("A quantidade e o preço devem ser maiores que zero!")
            return

        if nome in estoque:
            estoque[nome]["quantidade"] += qtd
        else:
            estoque[nome] = {"quantidade": qtd, "preco": preco}

        self.nome_input.text = ""
        self.qtd_input.text = ""
        self.preco_input.text = ""
        salvar_estoque_firebase()
        self.atualizar_estoque()
        self.mensagem(f"Produto '{nome}' cadastrado!")

    def atualizar_estoque(self):
        self.estoque_layout.clear_widgets()
        for produto, dados in estoque.items():
            btn_vender = Button(
                text=f"{produto} | {dados['quantidade']} unid | R$ {dados['preco']:.2f}",
                size_hint_y=None,
                height=50,
                background_color=(1, 1, 1, 1) if dados['quantidade'] > 0 else (1, 0.85, 0.85, 1),
                color=(0, 0, 0, 1),
                font_size=17
            )
            btn_vender.bind(on_press=lambda instance, p=produto: self.registrar_venda(p))
            self.estoque_layout.add_widget(btn_vender)

    def registrar_venda(self, produto):
        if estoque[produto]["quantidade"] > 0:
            estoque[produto]["quantidade"] -= 1
            total = estoque[produto]["preco"]
            vendas.append({"produto": produto, "quantidade": 1, "total": total})
            salvar_estoque_firebase()
            salvar_vendas_firebase()
            self.atualizar_estoque()
            self.mensagem(f"Venda registrada: {produto} - R$ {total:.2f}")
        else:
            self.mensagem("Estoque insuficiente!")

    def relatorio_vendas(self, instance):
        if not vendas:
            self.mensagem("Nenhuma venda registrada ainda.")
            return
        relatorio = ""
        total_geral = 0
        for venda in vendas:
            relatorio += f"{venda['produto']} - {venda['quantidade']} unid - R$ {venda['total']:.2f}\n"
            total_geral += venda["total"]
        relatorio += f"\nTotal de vendas: R$ {total_geral:.2f}"
        self.mensagem(relatorio)

    def mensagem(self, texto):
        box = BoxLayout(orientation='vertical', padding=10, spacing=10)
        lbl = Label(text=texto, font_size=18)
        btn = Button(text="OK", size_hint_y=None, height=40)
        box.add_widget(lbl)
        box.add_widget(btn)
        popup = Popup(title="Aviso", content=box, size_hint=(0.7, 0.4))
        btn.bind(on_press=popup.dismiss)
        popup.open()


if __name__ == "__main__":
    EstoqueApp().run()
