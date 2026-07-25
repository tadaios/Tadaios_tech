import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer, HRFlowable
)
from sqlalchemy.orm import Session
from app import models

PDF_DIR = "pdfs_gerados"
os.makedirs(PDF_DIR, exist_ok=True)

F  = 'Helvetica'
FB = 'Helvetica-Bold'
HORARIO_PADRAO = "das 08h00 às 11h30 e das 13h30 às 18h00"


def _p(text, style):
    return Paragraph(text, style)


def _blank(value, placeholder="___________________________"):
    """Retorna o valor ou um placeholder para caneta."""
    v = (value or "").strip()
    return v if v else placeholder


def _get_month_name(month_number):
    """Retorna o nome do mês em português."""
    months = {
        1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
        5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
        9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"
    }
    return months.get(month_number, "Mês inválido")


def gerar_pdf_contrato(contrato_id: int, db: Session):
    """Gera PDF do contrato em UMA PÁGINA com ReportLab."""
    try:
        contrato = db.query(models.Contrato).filter(
            models.Contrato.id == contrato_id
        ).first()
        if not contrato:
            print(f"Contrato {contrato_id} não encontrado")
            return None, None

        candidato = contrato.candidato
        pessoa    = contrato.pessoa
        ano_atual = datetime.now().year

        # ── Serviços ──────────────────────────────────────────────
        servicos_lista = []
        for item in contrato.itens:
            srv = db.query(models.ServicoPreco).filter(
                models.ServicoPreco.id == item.servico_preco_id
            ).first()
            servicos_lista.append({
                'nome':      srv.nome_servico      if srv else (item.observacao or 'Serviço'),
                'descricao': srv.descricao_servico if srv else '',
            })

        # ── Campos opcionais — lidos diretamente das colunas ──────
        data_ini_str = _blank(contrato.data_inicio_trabalho, "___/___/______")
        data_fim_str = _blank(contrato.data_fim_trabalho,    "___/___/______")
        local_str    = _blank(contrato.local_trabalho,
                              "___________________________________________")
        horario_str  = _blank(contrato.horario_trabalho, HORARIO_PADRAO)
        valor_str    = _blank(contrato.valor_manual, "R$_______________________")

        # Chave Pix — coluna dedicada
        pix_str = _blank(pessoa.pix)

        # ── Arquivo de saída ──────────────────────────────────────
        timestamp    = datetime.now().strftime('%Y%m%d_%H%M%S')
        pdf_filename = f"contrato_{contrato_id}_{timestamp}.pdf"
        pdf_path     = os.path.join(PDF_DIR, pdf_filename)

        doc = SimpleDocTemplate(
            pdf_path, pagesize=A4,
            topMargin=1.1*cm, bottomMargin=0.8*cm,
            leftMargin=1.8*cm, rightMargin=1.8*cm,
        )
        W = A4[0] - doc.leftMargin - doc.rightMargin

        # ── Estilos ───────────────────────────────────────────────
        s_title = ParagraphStyle('T',  fontName=FB, fontSize=9.5,
                                 alignment=1, spaceAfter=1, leading=12)
        s_sub   = ParagraphStyle('S',  fontName=F,  fontSize=7.5,
                                 alignment=1, spaceAfter=2, leading=10)
        s_bold  = ParagraphStyle('B',  fontName=FB, fontSize=7.5,
                                 spaceAfter=0, spaceBefore=3, leading=9)
        s_n     = ParagraphStyle('N',  fontName=F,  fontSize=7.5,
                                 spaceAfter=0, leading=9.5, alignment=4)  # justify
        s_n0    = ParagraphStyle('N0', fontName=F,  fontSize=7.5,
                                 spaceAfter=0, leading=9)
        s_assin = ParagraphStyle('AS', fontName=F,  fontSize=7.5,
                                 alignment=1, leading=10)
        s_resol = ParagraphStyle('RES', fontName=FB,  # ✅ Negrito para resolução
                                 fontSize=7.5, alignment=4,  # ✅ Justificado
                                 spaceAfter=0, leading=9.5)

        story = []

        # ── Título ────────────────────────────────────────────────
        story.append(_p(
            f"CONTRATO DE PRESTAÇÃO DE SERVIÇOS DE CAMPANHA – ELEIÇÕES {ano_atual}",
            s_title
        ))
        story.append(_p("(LEI FEDERAL Nº 9.504/97)", s_sub))

        # ── Contratante (linha única) ─────────────────────────────
        story.append(_p(
            f"<b>CONTRATANTE:</b> {candidato.nome_completo} &nbsp;&nbsp;"
            f"<b>CNPJ Nº</b> {candidato.cnpj_campanha}",
            s_n0
        ))
        story.append(Spacer(1, 2))

        
        

        # ── Tabela CONTRATADO COM ALINHAMENTO PERFEITO ──
        nome_upper  = pessoa.nome_completo.upper()
        nasc_str    = (pessoa.data_nascimento.strftime('%d/%m/%Y')
                    if pessoa.data_nascimento else "___/___/______")
        end_parts   = [pessoa.endereco or ""]
        if pessoa.numero_endereco: end_parts.append(pessoa.numero_endereco)
        if pessoa.bairro:          end_parts.append(pessoa.bairro)
        end_str     = ", ".join(filter(None, end_parts)) or "___________________________"
        cidade_str  = f"{pessoa.cidade or candidato.municipio}/{candidato.uf}"
        banco_str   = _blank(pessoa.banco,    "__________")
        agencia_str = _blank(pessoa.agencia,  "__________")
        conta_str   = _blank(pessoa.conta,    "__________")
        tel_str     = _blank(pessoa.telefone)

        CINZA1 = colors.HexColor('#d4d4d4')
        CINZA2 = colors.HexColor('#ebebeb')

        # 🔧 Estilos específicos para alinhamento
        s_label_right = ParagraphStyle('LabelRight', fontName=FB, fontSize=7.5,
                                       spaceAfter=0, leading=9, alignment=2)  # 2 = RIGHT
        s_value_left = ParagraphStyle('ValueLeft', fontName=F, fontSize=7.5,
                                      spaceAfter=0, leading=9, alignment=0)   # 0 = LEFT

        # 🔧 Larguras otimizadas
        # Col1: 2.4cm (rótulos) | Col2: 6.3cm (valores) | Col3: 2.4cm (rótulos) | Col4: 5.1cm (valores)
        tbl_c = Table([
            # Linha 0: CONTRATADO + Nome (mesclado)
            [Paragraph("<b>CONTRATADO:</b>", s_label_right), 
             Paragraph(f"<b>{nome_upper}</b>", s_value_left), 
             "", ""],
            
            # Linha 1: CPF + Telefone
            [Paragraph("<b>CPF nº:</b>", s_label_right), 
             Paragraph(pessoa.cpf, s_value_left),
             Paragraph("<b>Telefone:</b>", s_label_right), 
             Paragraph(tel_str, s_value_left)],
            
            # Linha 2: Data Nasc. + Chave Pix
            [Paragraph("<b>Data Nasc.:</b>", s_label_right), 
             Paragraph(nasc_str, s_value_left),
             Paragraph("<b>Chave Pix:</b>", s_label_right), 
             Paragraph(pix_str, s_value_left)],
            
            # Linha 3: Endereço + Cidade/UF
            [Paragraph("<b>Endereço:</b>", s_label_right), 
             Paragraph(end_str, s_value_left),
             Paragraph("<b>Cidade/UF:</b>", s_label_right), 
             Paragraph(cidade_str, s_value_left)],
            
            # Linha 4: Inf. Bancárias (ocupa 3 colunas)
            [Paragraph("<b>Inf. Bancárias:</b>", s_label_right), 
             Paragraph(f"Banco: {banco_str}   Ag.: {agencia_str}   Conta: {conta_str}", s_value_left),
             "", ""],
        ], colWidths=[2.4*cm, 6.3*cm, 2.4*cm, 5.1*cm])

        tbl_c.setStyle(TableStyle([
            ('FONTSIZE',      (0,0), (-1,-1), 7.5),
            ('FONTNAME',      (0,0), (-1,-1), F),
            ('GRID',          (0,0), (-1,-1), 0.4, colors.black),
            ('BACKGROUND',    (0,0), (0,-1),  CINZA1),   # Coluna 1 (rótulos)
            ('BACKGROUND',    (2,0), (2,-1),  CINZA1),   # Coluna 3 (rótulos)
            ('BACKGROUND',    (0,0), (-1, 0), CINZA2),   # Linha do cabeçalho
            ('SPAN',          (1,0), (3,0)),              # Nome ocupa colunas 2-4
            ('SPAN',          (1,4), (3,4)),              # Inf. bancária ocupa colunas 2-4
            ('VALIGN',        (0,0), (-1,-1), 'MIDDLE'),
            ('ALIGN',         (0,0), (0,-1), 'RIGHT'),    # Rótulos esquerda à direita
            ('ALIGN',         (2,0), (2,-1), 'RIGHT'),    # Rótulos direita à direita
            ('ALIGN',         (1,0), (1,-1), 'LEFT'),     # Valores esquerda à esquerda
            ('ALIGN',         (3,0), (3,-1), 'LEFT'),     # Valores direita à esquerda
            ('TOPPADDING',    (0,0), (-1,-1), 2),
            ('BOTTOMPADDING', (0,0), (-1,-1), 2),
            ('LEFTPADDING',   (0,0), (-1,-1), 3),
            ('RIGHTPADDING',  (0,0), (-1,-1), 3),
        ]))
        story.append(tbl_c)
        story.append(Spacer(1, 3))

        # ── Cláusula 1 — Objeto (LISTA VERTICAL) ───────────────────
        story.append(_p("CLÁUSULA PRIMEIRA – OBJETO:", s_bold))
        
        # Texto introdutório
        obj_intro = ("É objeto do presente contrato de prestação de serviços para CAMPANHA ELEITORAL "
                    "os itens abaixo discriminados:")
        story.append(_p(obj_intro, s_n))
        story.append(Spacer(1, 2))
        
        # Lista de serviços: UM ABAIXO DO OUTRO
        for i, s in enumerate(servicos_lista, 1):
            letra = chr(96 + i)  # a), b), c)...
            # Formata cada item como parágrafo separado
            item_text = f"<b>{letra})</b> <b>{s['nome']}</b>"
            if s['descricao']:
                item_text += f" – {s['descricao']}"
            story.append(_p(item_text, s_n))
            story.append(Spacer(1, 1))  # Espaço pequeno entre itens
        
        story.append(Spacer(1, 2))

        # ── Cláusula 2 — Valor ────────────────────────────────────
        story.append(_p("CLÁUSULA SEGUNDA – VALOR:", s_bold))
        story.append(_p(
            f"O valor a ser pago ao prestador de serviço será de <b>{valor_str}</b>, "
            "mediante cheque nominal ou transferência bancária/Pix.",
            s_n
        ))

        # ── Cláusula 3 — Prazo e Horário ──────────────────────────
        story.append(_p("CLÁUSULA TERCEIRA – PRAZO E HORÁRIO DE TRABALHO:", s_bold))
        story.append(_p(
            f"O prazo da prestação de serviço se dará a contar de <b>{data_ini_str}</b> "
            f"até o dia <b>{data_fim_str}</b>, de segunda a sexta feira, no horário comercial, "
            f"compreendido {horario_str}, podendo ser rescindido a qualquer tempo a critério "
            "das partes (podendo ser trocado nos dias da semana em dias de finais de semana em "
            "caso de necessidade ou evento de campanha). "
            f"<b>Local de trabalho:</b> {local_str}, "
            "a ser designado pelo CONTRATANTE, observada as formalidades legais.",
            s_n
        ))

        # ── Cláusula 4 — Fundamentação ────────────────────────────
        story.append(_p("CLÁUSULA QUARTA – DA FUNDAMENTAÇÃO JURÍDICA DO CONTRATO:", s_bold))
        story.append(_p(
            "Art. 26, VII da Lei Federal nº 9.504/97 (Lei das Eleições). "
            "<b>§1º</b> – Fica o(a) CONTRATADO(a) obrigado à emissão de relatórios referentes "
            "às suas atividades, sob pena de devolução dos recursos recebidos provenientes do "
            "FEFC ou do Fundo Partidário – FP. "
            "<b>§2º</b> – Os valores pagos levam em consideração a complexidade das atividades, "
            "o nível de confiança, o acesso às informações estratégicas da campanha e os preços "
            "praticados no mercado.",
            s_n
        ))

        # ── Cláusula 5 — Inexistência de Vínculo ─────────────────
        story.append(_p("CLÁUSULA QUINTA – INEXISTÊNCIA DE VÍNCULO EMPREGATÍCIO:", s_bold))
        story.append(_p(
            "O presente contrato <b>não gera vínculo empregatício</b>, nos termos do art. 100 da "
            "Lei nº 9.504/97, aplicando-se à pessoa física contratada o disposto na alínea h do "
            "inciso V do art. 12 da Lei nº 8.212/1991. <b>Parágrafo Único</b> – Fica a cargo do "
            "Contribuinte Individual a contribuição de Previdência Social.",
            s_n
        ))

        # ── Cláusula 6 — Obrigações ───────────────────────────────
        story.append(_p("CLÁUSULA SEXTA – DAS OBRIGAÇÕES:", s_bold))
        story.append(_p(
            "O Prestador de Serviço deverá agir com diligência e estrita observância da "
            "legislação eleitoral, civil e criminal. "
            "<b>Parágrafo Único</b> – O contrato será rescindido de forma imediata quando "
            "descumpridas quaisquer cláusulas ou houver transgressão à legislação eleitoral.",
            s_n
        ))

        # ── Cláusula 7 — Foro ─────────────────────────────────────
        story.append(_p("CLÁUSULA SÉTIMA – DO FORO:", s_bold))
        story.append(_p(
            f"Fica eleito o Foro da Comarca de {candidato.municipio}/{candidato.uf} "
            "para dirimir quaisquer dúvidas decorrentes do presente instrumento.",
            s_n
        ))
        story.append(Spacer(1, 4))

        # ── Local e Data (com mês em português) ───────────────────
        now = datetime.now()
        dia = now.day
        mes_numero = now.month
        mes_nome = _get_month_name(mes_numero)
        ano = now.year
        data_formatada = f"{dia} de {mes_nome} de {ano}"
        
        story.append(_p(
            f"{candidato.municipio}/{candidato.uf}, {data_formatada}.",
            ParagraphStyle('DT', fontName=F, fontSize=7.5, alignment=1)
        ))
        story.append(Spacer(1, 8))

        # ── Assinaturas lado a lado ───────────────────────────────
        linha = "_" * 42
        assin = Table([
            [_p(f"{linha}<br/><b>{candidato.nome_completo}</b><br/>"
                f"Candidato / Contratante – CNPJ: {candidato.cnpj_campanha}", s_assin),
             _p(f"{linha}<br/><b>{nome_upper}</b><br/>"
                f"Contratado(a) – CPF: {pessoa.cpf}", s_assin)],
        ], colWidths=[W * 0.5 - 0.3*cm, W * 0.5 - 0.3*cm], hAlign='CENTER')
        assin.setStyle(TableStyle([
            ('ALIGN',        (0,0), (-1,-1), 'CENTER'),
            ('VALIGN',       (0,0), (-1,-1), 'TOP'),
            ('LEFTPADDING',  (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        story.append(assin)
        story.append(Spacer(1, 5))

        # ── Resolução TSE — rodapé (em negrito e justificado) ─────
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
        story.append(Spacer(1, 2))
        story.append(_p(
            "<b>RESOLUÇÃO Nº 23.607, DE 17 DE DEZEMBRO DE 2019 – TSE.</b><br/>"
            "Art. 35, § 12: As despesas com pessoal devem ser detalhadas com a identificação "
            "integral das pessoas prestadoras de serviço, dos locais de trabalho, das horas "
            "trabalhadas, da especificação das atividades executadas e da justificativa do "
            "preço contratado.",
            s_resol
        ))

        doc.build(story)
        tamanho = os.path.getsize(pdf_path)
        print(f"✅ PDF gerado: {pdf_path} ({tamanho} bytes)")
        return pdf_path, pdf_filename

    except Exception as e:
        print(f"❌ Erro ao gerar PDF: {e}")
        import traceback; traceback.print_exc()
        return None, None