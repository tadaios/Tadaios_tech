import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes
from sqlalchemy import func
from app.database import SessionLocal
from app import models
from app.utils import encurtar_url
from app.config import settings

TOKEN = settings.TELEGRAM_BOT_TOKEN

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🤖 Sistema de Contratos Eleitorais\n/contratos - Últimos contratos\n/buscar CPF - Buscar pessoa\n/stats - Estatísticas", parse_mode="Markdown")

async def listar_contratos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    db = SessionLocal()
    contratos = db.query(models.Contrato).order_by(models.Contrato.id.desc()).limit(10).all()
    if contratos:
        msg = "📄 Últimos contratos:\n\n"
        for c in contratos:
            pessoa = db.query(models.Pessoa).filter(models.Pessoa.id == c.pessoa_id).first()
            candidato = db.query(models.Candidato).filter(models.Candidato.id == c.candidato_id).first()
            msg += f"• {pessoa.nome_completo} - R$ {c.valor_total_contrato:.2f} ({candidato.nome_urna})\n"
        await update.message.reply_text(msg)
    else:
        await update.message.reply_text("Nenhum contrato encontrado.")
    db.close()

async def buscar_pessoa(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Use: /buscar CPF")
        return
    db = SessionLocal()
    pessoa = db.query(models.Pessoa).filter(models.Pessoa.cpf == context.args[0]).first()
    if pessoa:
        contratos = db.query(models.Contrato).filter(models.Contrato.pessoa_id == pessoa.id).all()
        msg = f"👤 {pessoa.nome_completo}\nCPF: {pessoa.cpf}\nTotal contratos: {len(contratos)}\nValor: R$ {sum(c.valor_total_contrato for c in contratos):.2f}"
        await update.message.reply_text(msg)
    else:
        await update.message.reply_text("Pessoa não encontrada.")
    db.close()

async def estatisticas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    db = SessionLocal()
    total_candidatos = db.query(models.Candidato).count()
    total_contratos = db.query(models.Contrato).count()
    valor_total = db.query(func.sum(models.Contrato.valor_total_contrato)).scalar() or 0
    msg = f"📊 Estatísticas\n👥 Candidatos: {total_candidatos}\n📄 Contratos: {total_contratos}\n💰 Valor total: R$ {float(valor_total):.2f}"
    await update.message.reply_text(msg)
    db.close()

def run_bot():
    if not TOKEN:
        print("⚠️ TELEGRAM_BOT_TOKEN não configurado")
        return
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("contratos", listar_contratos))
    app.add_handler(CommandHandler("buscar", buscar_pessoa))
    app.add_handler(CommandHandler("stats", estatisticas))
    print("🤖 Bot do Telegram iniciado!")
    app.run_polling()

if __name__ == "__main__":
    run_bot()