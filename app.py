from flask import Flask, send_file, request
import os
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor

app = Flask(__name__)

# Route pour afficher le formulaire HTML (utile pour le démarrage, mais l'interaction est via POST)
@app.route('/')
def home():
    return "Le serveur Flask est en cours d'exécution. Accédez à la page du formulaire pour générer le CV."

@app.route('/download-pdf', methods=['POST'])
def download_pdf():
    # --- 1. Extraction des données du formulaire ---
    
    form_data = request.form
    
    # Informations de base
    first_name = form_data.get('firstName', 'Prénom')
    # BUG CORRIGÉ ICI : utilisation de form_data au lieu de form_name
    last_name = form_data.get('lastName', 'Nom') 
    email = form_data.get('email', 'email@exemple.com')
    summary = form_data.get('summary', 'Description professionnelle non fournie.')

    # Compétences Cruciales
    crucial_skills = []
    skill_count = 1
    while True:
        title = form_data.get(f'skillGroupTitle-{skill_count}')
        details = form_data.get(f'skillDetails-{skill_count}')
        if not title and not details:
            break
        if title and details:
            crucial_skills.append({'title': title.strip(), 'details': details.strip()})
        skill_count += 1
        
    # Expériences Professionnelles
    experiences = []
    exp_count = 1
    while True:
        title = form_data.get(f'jobTitle-{exp_count}')
        company = form_data.get(f'companyName-{exp_count}')
        
        if not title and not company:
            break
        
        if title or company:
            # Récupérer les listes d'opérations. Assurez-vous que les entrées vides sont filtrées.
            operations_raw = form_data.getlist(f'operation-{exp_count}[]')
            operations = [op for op in operations_raw if op.strip()]
            
            # Formatage des dates/localisation
            dates = f"{form_data.get(f'startDate-{exp_count}', 'Date de début')} - {form_data.get(f'endDate-{exp_count}', 'Aujourd\'hui')}"
            
            location_info = []
            if form_data.get(f'companyAddress-{exp_count}'):
                 location_info.append(form_data.get(f'companyAddress-{exp_count}'))
            if form_data.get(f'companyPhone-{exp_count}'):
                 location_info.append(form_data.get(f'companyPhone-{exp_count}'))
            
            details_line = ", ".join(location_info)
            if details_line:
                details_line = f" ({details_line})"

            experiences.append({
                'header': f"{title} | {company}",
                'details': f"{dates}{details_line}",
                'operations': operations
            })
        exp_count += 1

    # Éducation
    educations = []
    edu_count = 1
    while True:
        institution = form_data.get(f'institution-{edu_count}')
        degree = form_data.get(f'degree-{edu_count}')
        
        if not institution and not degree:
            break
        
        if institution or degree:
            educations.append({
                'header': f"{degree} en {form_data.get(f'fieldOfStudy-{edu_count}', 'Filière')}",
                'details': f"{institution} ({form_data.get(f'graduationYear-{edu_count}', 'Année')})"
            })
        edu_count += 1
        
    # Langues
    languages = []
    lang_names = form_data.getlist('language[]')
    lang_levels = form_data.getlist('level[]')
    
    for name, level in zip(lang_names, lang_levels):
        if name.strip():
            languages.append(f"{name} ({level.capitalize()})")

    # --- 2. Génération du PDF (ReportLab) ---
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, leftMargin=72, rightMargin=72, topMargin=50, bottomMargin=50)
    styles = getSampleStyleSheet()

    # Définir des styles personnalisés (inchangés car ils sont bien définis)
    styles.add(ParagraphStyle(name='TitleCV', fontSize=24, spaceAfter=6, alignment=1, textColor=HexColor('#0d1b2a')))
    styles.add(ParagraphStyle(name='Contact', fontSize=10, spaceAfter=18, alignment=1, textColor=HexColor('#4361ee')))
    styles.add(ParagraphStyle(name='SectionHeading', fontSize=14, spaceBefore=18, spaceAfter=6, textColor=HexColor('#4cc9f0'), fontName='Helvetica-Bold'))
    styles.add(ParagraphStyle(name='JobHeader', fontSize=11, fontName='Helvetica-Bold', spaceBefore=6, textColor=HexColor('#1b263b')))
    styles.add(ParagraphStyle(name='JobDetails', fontSize=10, fontName='Helvetica', spaceAfter=2, textColor=HexColor('#4361ee')))
    styles.add(ParagraphStyle(name='OperationBullet', fontSize=10, fontName='Helvetica', leftIndent=20))
    styles.add(ParagraphStyle(name='NormalSmall', fontSize=10, fontName='Helvetica', spaceAfter=12))
    styles.add(ParagraphStyle(name='CrucialSkillTitle', fontSize=10, fontName='Helvetica-Bold', textColor=HexColor('#1b263b')))
    styles.add(ParagraphStyle(name='CrucialSkillDetails', fontSize=10, fontName='Helvetica', spaceAfter=6))
    
    story = []

    # Le reste de la logique de ReportLab (création du document) est inchangée et correcte.
    story.append(Paragraph(f"{first_name} {last_name}", styles['TitleCV']))
    story.append(Paragraph(email, styles['Contact']))
    
    # RÉSUMÉ PROFESSIONNEL
    story.append(Paragraph("RÉSUMÉ PROFESSIONNEL", styles['SectionHeading']))
    story.append(Paragraph(summary, styles['NormalSmall']))
    story.append(Spacer(1, 6))

    # COMPÉTENCES CRUCIALES
    if crucial_skills:
        story.append(Paragraph("COMPÉTENCES CRUCIALES", styles['SectionHeading']))
        for group in crucial_skills:
            story.append(Paragraph(f"• {group['title']}:", styles['CrucialSkillTitle']))
            story.append(Paragraph(f"{group['details']}", styles['CrucialSkillDetails']))
        story.append(Spacer(1, 6))

    # EXPÉRIENCE PROFESSIONNELLE
    if experiences:
        story.append(Paragraph("EXPÉRIENCE PROFESSIONNELLE", styles['SectionHeading']))
        for exp in experiences:
            story.append(Paragraph(exp['header'], styles['JobHeader']))
            story.append(Paragraph(exp['details'], styles['JobDetails']))
            for op in exp['operations']:
                story.append(Paragraph(f"• {op}", styles['OperationBullet']))
        story.append(Spacer(1, 6))

    # ÉDUCATION
    if educations:
        story.append(Paragraph("ÉDUCATION ET DIPLÔMES", styles['SectionHeading']))
        for edu in educations:
            story.append(Paragraph(edu['header'], styles['JobHeader']))
            story.append(Paragraph(edu['details'], styles['JobDetails']))
        story.append(Spacer(1, 6))

    # LANGUES
    if languages:
        story.append(Paragraph("LANGUES", styles['SectionHeading']))
        story.append(Paragraph(" | ".join(languages), styles['NormalSmall']))
        
    doc.build(story)
    buffer.seek(0)
    
    # Retourner le PDF
    filename = f"CV_{first_name.replace(' ', '_')}_{last_name.replace(' ', '_')}.pdf"
    return send_file(buffer, as_attachment=True, download_name=filename, mimetype='application/pdf')

# Bloc main pour l'exécution
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)