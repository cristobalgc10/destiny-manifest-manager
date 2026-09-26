// Real definitions from capture 2. Availability and reward data are not present here.
export const activities = [
  {
    hash: 135431604,
    name: { es: 'Gambito', en: 'Gambit' },
    location: { es: 'Lugar no registrado', en: 'Location not recorded' },
    description: {
      es: 'Definición estática del Manifest. No confirma rotación ni recompensas actuales.',
      en: 'Static Manifest definition. It does not confirm current rotation or rewards.'
    },
    image: '/img/theme/destiny/bgs/pgcrs/placeholder.jpg',
    icon: '/img/misc/missing_icon_d2.png',
    rewards: []
  },
  {
    hash: 1164220121,
    name: { es: 'Costa Esmeralda', en: 'Emerald Coast' },
    location: { es: 'Zona Muerta Europea, la Tierra', en: 'European Dead Zone, Earth' },
    description: { es: 'Definición estática del Manifest. No confirma rotación ni recompensas actuales.', en: 'Static Manifest definition. It does not confirm current rotation or rewards.' },
    image: '/img/destiny_content/pgcr/gambit_badlands.jpg',
    icon: '/img/misc/missing_icon_d2.png',
    rewards: []
  },
  {
    hash: 3575061467,
    name: { es: 'Catedral de las cicatrices', en: 'Cathedral of Scars' },
    location: { es: 'La Ciudad Onírica, la red de Vesta', en: 'The Dreaming City, The Vestian Web' },
    description: { es: 'Definición estática del Manifest. No confirma rotación ni recompensas actuales.', en: 'Static Manifest definition. It does not confirm current rotation or rewards.' },
    image: '/img/destiny_content/pgcr/gambit_dreamycliffs.jpg',
    icon: '/img/misc/missing_icon_d2.png',
    rewards: []
  }
];

export const sampleItem = {
  hash: 3844694310,
  name: { es: 'Conejo de Jade', en: 'The Jade Rabbit' },
  type: { es: 'Fusil de explorador · Excepcional', en: 'Scout Rifle · Exotic' },
  icon: '/common/destiny2_content/icons/f513e68c68d76392cffd52d94cc1410a.jpg',
  screenshot: '/common/destiny2_content/screenshots/3844694310.jpg'
};

export function gameImage(path) {
  if (!path || path.includes('missing_icon') || path.includes('/placeholder.')) return null;
  return `https://www.bungie.net${path}`;
}

const normalize = (value) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase();

export function filterActivities(locale, query, imageOnly) {
  const needle = normalize(query.trim());
  return activities.filter((activity) =>
    (!imageOnly || gameImage(activity.image)) &&
    (!needle || normalize(`${activity.name[locale]} ${activity.location[locale]}`).includes(needle))
  );
}
