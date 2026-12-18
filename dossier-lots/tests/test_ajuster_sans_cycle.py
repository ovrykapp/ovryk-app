"""Ajuster la charge sur un mouvement SANS cycle : le pourcentage est enregistré à 2 décimales (et non arrondi à l'entier),
donc +2,5 kg donne bien +2,5 kg même avec un gros 1RM (1 % = 4 kg à 400 kg de 1RM).
Données FABRIQUÉES. Usage : python3 test_ajuster_sans_cycle.py <dossier de travail>."""
import json
from restore_commun import *
from playwright.sync_api import sync_playwright

def data_base():
    d = dataset('aj', 1, 1)
    e = ex('ex-gros', 'Gros Squat'); e['oneRepMax'] = 400
    d['exercises'] = [e]; d['routines'] = []; d['sessions'] = []; d['forceCycles'] = {}
    return d

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, page, errors = fresh(b, data_base()); home(page)
    page.click('.nav-btn[data-target="seance"]'); page.wait_for_timeout(250)
    page.click('#seance-start-empty-btn'); page.wait_for_timeout(400)
    page.click('#seance-add-exercise-btn'); page.wait_for_timeout(300)
    page.fill('#seance-picker-search', 'Gros'); page.wait_for_timeout(200)
    page.locator('#seance-exercise-picker .picker-row', has_text='Gros Squat').first.click(); page.wait_for_timeout(500)
    if page.is_visible('#confirm-modal-confirm'): page.click('#confirm-modal-confirm'); page.wait_for_timeout(300)
    page.locator('button', has_text='Ajuster la charge').first.click(); page.wait_for_timeout(250)
    kg0 = page.locator('.haltero-charge-card', has_text='Charge de la série').first.locator('.haltero-charge-kg').inner_text().replace('kg', '').strip().replace('.', ',')
    page.locator('.haltero-charge-step', has_text='+2,5').first.click(); page.wait_for_timeout(250)
    kg1 = page.locator('.haltero-charge-card', has_text='Charge de la série').first.locator('.haltero-charge-kg').inner_text().replace('kg', '').strip().replace('.', ',')
    live = [s for s in jget(page, 'ovryk.sessions') if s['status'] == 'in_progress'][0]
    pct = live['exercises'][0]['sets'][0]['percent1rm']
    check(kg0 == '240' and kg1 == '242,5', 'bouton +2,5 : %s kg puis %s kg (attendu 240 puis 242,5)' % (kg0, kg1))
    check(abs(pct - 60.63) < 0.01, 'pourcentage enregistré à 2 décimales : %s (attendu 60,63)' % pct)
    check(not errors, 'aucune erreur JS : %s' % errors[:1])
    ctx.close()
done()
