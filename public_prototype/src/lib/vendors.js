// Real capture 2 Manifest definitions. These are possible catalog items and
// destinations, not observations of a vendor's current location or stock.
const city = { es: 'La Última Ciudad', en: 'The Last City' };

const vanguardItems = [
  { hash: 1201773703, name: { es: 'Entrega de la Aurora', en: 'Dawning Delivery' }, icon: '/common/destiny2_content/icons/7487293d3d73e41175d68e8e3a593091.jpg' },
  { hash: 174910288, name: { es: 'Distintivo de la inquisición', en: 'Mark of Inquisition' }, icon: '/common/destiny2_content/icons/589e63981c34a73de1c17a18ba2a9c57.jpg' },
  { hash: 2317046938, name: { es: 'Fantasma Sombrío', en: 'Shadow Specter' }, icon: '/common/destiny2_content/icons/61d592fa132bcd70e6ba92f691ebbdff.jpg' },
  { hash: 3573886331, name: { es: 'Banda de Quirón', en: 'Bond of Chiron' }, icon: '/common/destiny2_content/icons/f0b27629b289c93ab08dace9f2144c8c.jpg' },
  { hash: 2793382470, name: { es: 'Carcasa Órbita Wisteria', en: 'Wisteria Orbit Shell' }, icon: '/common/destiny2_content/icons/b91b7be8f9329549ab9bbb09ec8bab01.jpg' },
  { hash: 1263710510, name: { es: 'Siempre al norte', en: 'Always North' }, icon: '/common/destiny2_content/icons/6c126d77b783a70d14cd8d8ec6ec3eff.jpg' },
  { hash: 4030297244, name: { es: 'Aproximación Espinosa', en: 'Buckthorn Approach' }, icon: '/common/destiny2_content/icons/13ec15f7fd4631f986583b9911140e66.jpg' },
  { hash: 1013544390, name: { es: 'Conducción Mimética', en: 'Mimesis Drive' }, icon: '/common/destiny2_content/icons/8c2e74c11e422c718134403571f5b85e.jpg' }
];

const armoryItems = [
  { hash: 3635232671, name: { es: 'Trachinus', en: 'Trachinus' }, icon: '/common/destiny2_content/icons/6752ac48084bc30eda97ae70e6c5c63c.jpg' },
  { hash: 51129316, name: { es: 'Inquisidora', en: 'The Inquisitor' }, icon: '/common/destiny2_content/icons/00df071a4d80945596e89df187b8ccc2.jpg' },
  { hash: 318443586, name: { es: 'Decreto imperial', en: 'Imperial Decree' }, icon: '/common/destiny2_content/icons/21f52e673f504d0b265c7bd5e6c8c99e.jpg' },
  { hash: 557165046, name: { es: 'Caminante de Riis', en: 'Riiswalker' }, icon: '/common/destiny2_content/icons/420f8b4de34a98ff1d8d8d992359eb6a.jpg' },
  { hash: 92459755, name: { es: 'Supercúmulo', en: 'Supercluster' }, icon: '/common/destiny2_content/icons/415d9aa25b52018d758df752bde0d73b.jpg' },
  { hash: 2531963421, name: { es: 'Sin Indultos', en: 'No Reprieve' }, icon: '/common/destiny2_content/icons/8fc1ebb348ac04359092ee43d4c51ebb.jpg' },
  { hash: 1298672084, name: { es: 'Paradoja Perfecta', en: 'Perfect Paradox' }, icon: '/common/destiny2_content/icons/fb27afcf6cb34ca3ef2540af6b87c034.jpg' },
  { hash: 499245245, name: { es: 'Ocultismo IV', en: 'Ded Gramarye IV' }, icon: '/common/destiny2_content/icons/e3a15797822c1b748cc5fbdfba4b0323.jpg' }
];

export const vendors = [
  {
    hash: 69482069,
    name: { es: 'Comandante Zavala', en: 'Commander Zavala' },
    subtitle: { es: 'Vanguardia de titanes', en: 'Titan Vanguard' },
    description: { es: 'El resuelto comandante Zavala asesora a los guardianes sobre todas las actividades relacionadas con la Vanguardia.', en: 'The resolute Commander Zavala advises Guardians on all Vanguard-related activities.' },
    icon: '/common/destiny2_content/icons/23c0e6842a349c48fc7e35a34357f618.png',
    portrait: '/common/destiny2_content/icons/0a599ca6fad56a014f14475b73a6a1d8.jpg',
    background: '/img/destiny_content/factions/vendors/strikes-commander-zavala.jpg',
    possibleDestinations: [city],
    catalogCount: 64,
    possibleItems: vanguardItems
  },
  {
    hash: 1990023985,
    name: { es: 'Ada-1', en: 'Ada-1' },
    subtitle: { es: 'Síntesis de armaduras', en: 'Armor Synthesis' },
    description: { es: 'Prototipo avanzado de exo y celadora de la Armería Negra.', en: 'Advanced Prototype Exo and warden of the Black Armory.' },
    icon: '/common/destiny2_content/icons/39781248e463a12960cd69bcf6c4059f.png',
    portrait: '/common/destiny2_content/icons/f2af0324ed9aed5186fef3d3e6873b62.jpg',
    background: '/img/destiny_content/factions/vendors/tower-ada-shooting-range.jpg',
    possibleDestinations: [city],
    catalogCount: 48,
    possibleItems: armoryItems
  },
  {
    hash: 307884248,
    name: { es: 'Banshee-44', en: 'Banshee-44' },
    subtitle: { es: 'Armero', en: 'Gunsmith' },
    description: { es: 'Banshee-44 ha vivido muchas vidas. Como maestro armero de la Torre, solo ofrece a los guardianes lo mejor de lo mejor.', en: 'Banshee-44 has lived many lives. As master weaponsmith for the Tower, he supplies Guardians with only the best.' },
    icon: '/common/destiny2_content/icons/6806a4437b4498ef0210fb555812cf5e.png',
    portrait: '/common/destiny2_content/icons/3142923bc72bcd5a769badc26bd8b508.jpg',
    background: null,
    possibleDestinations: [],
    catalogCount: 48,
    possibleItems: armoryItems
  }
];

const normalize = (value) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase();

export function filterVendors(locale, query) {
  const needle = normalize(query.trim());
  return vendors.filter((vendor) => !needle || normalize([
    vendor.name[locale], vendor.subtitle[locale],
    ...vendor.possibleDestinations.map((destination) => destination[locale])
  ].join(' ')).includes(needle));
}
