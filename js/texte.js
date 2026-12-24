export const EN = {
  nav: 'Navigation', navExo: 'Exoplanets', navGeheim: 'Secret',
  intro: 'Two projects on the workbench. You may look at one of them.',
  hinweis: 'Move your mouse: you’re holding the lamp.', hinweisTouch: 'Drag your finger: you’re holding the lamp.',
  zettel: 'Job ticket', fuerStardance: 'For Stardance', fuerJufo: 'For Jugend forscht',
  exoTitel: 'Which exoplanets could be habitable?',
  exoText: 'A random forest looks for habitable worlds without knowing their radius or insolation. It only sees seven other values about star and planet, such as orbital period, mass and star temperature.',
  lDaten: 'Data', vDaten: 'NASA archive, 5,715 planets',
  lTest: 'Test', vTest: '1,715 planets, 10 of them habitable',
  lGefunden: 'Found', vGefunden: '8 of 10, plus 17 false alarms', lWerkzeug: 'Tools',
  exoModell: 'The ten balls on the model are those ten planets, sized by radius and sorted from the inside out by insolation. Two are unpainted: the model missed them.',
  exoLabel: '“Habitable” here means 0.25 to 1.5 times the insolation of Earth and 0.5 to 1.6 Earth radii.',
  linkSeite: 'See the project site', linkCode: 'Code on GitHub', linkStardance: 'What is Stardance?',
  gTitel: 'Secret.', gText: 'This project is still in Jugend forscht, a German science competition for young people. Until that’s over, the cloth stays on.',
  lTitel: 'Title', lThema: 'Topic', geschwaerzt: 'redacted', lFrei: 'Release', vFrei: 'after the competition',
  lupfen: 'Lift the cloth', endeTitel: 'There’s more on GitHub.',
  antworten: ['Nice try.', 'Now the fuse has blown too.', 'After the competition. Promise.'],
  schild: (p) => [`${p.r.toLocaleString('en')} Earth radii`, `${p.s.toLocaleString('en')} × Earth’s insolation`, p.ok ? `Model: ${p.p} % habitable, found` : `Model: ${p.p} % habitable, missed`],
  titel: 'Javin Wittig – Workbench',
};
export const DE = {
  hinweisTouch: 'Zieh mit dem Finger: Du hältst die Lampe.',
  antworten: ['Netter Versuch.', 'Jetzt ist auch noch die Sicherung raus.', 'Nach dem Wettbewerb. Versprochen.'],
  schild: (p) => [`${p.r.toLocaleString('de')} Erdradien`, `${p.s.toLocaleString('de')} × Einstrahlung der Erde`, p.ok ? `Modell: ${p.p} % bewohnbar, gefunden` : `Modell: ${p.p} % bewohnbar, übersehen`],
  titel: 'Javin Wittig – Werkbank',
};
// Werte aus planets.json (Testdaten im Repo Nasa_Exoplanet), Reihenfolge wie im Modell von innen nach außen
export const PLANETEN = [
  { r: 1.458, s: 1.44, p: 34, ok: 1 }, { r: 1.12, s: 1.4, p: 68, ok: 1 }, { r: 1.29, s: 1.2, p: 40, ok: 1 }, { r: 1.6, s: .81, p: 3, ok: 0 }, { r: 1.06, s: .75, p: 26, ok: 1 },
  { r: 1.03, s: .67, p: 99, ok: 1 }, { r: 1.55, s: .67, p: 7, ok: 0 }, { r: 1.16, s: .6, p: 98, ok: 1 }, { r: 1.045, s: .373, p: 100, ok: 1 }, { r: 1.17, s: .3, p: 67, ok: 1 }];
