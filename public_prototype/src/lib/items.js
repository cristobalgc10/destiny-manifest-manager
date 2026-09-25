import { perfectParadox } from './perfect-paradox.js';

// Snapshot of related Manifest definitions from capture 2, not live item or account state.
// Item 253843484, its referenced plugs, stats, damage type, collectible and lore.
export const turncoat = {
  hash: 253843484,
  capture: 2,
  icon: '/common/destiny2_content/icons/39441735ec0f1e7f7760775f6ee4bd24.jpg',
  screenshot: '/common/destiny2_content/screenshots/253843484.jpg',
  damageIcon: '/common/destiny2_content/icons/DestinyDamageTypeDefinition_ceb2f6197dccf3958bb31cc783eb97a0.png',
  ammoType: 1,
  stats: [
    { hash: 4043523819, value: 84, scale: 'bar', label: { es: 'Impacto', en: 'Impact' } },
    { hash: 1240592695, value: 45, scale: 'bar', label: { es: 'Alcance', en: 'Range' } },
    { hash: 155624089, value: 51, scale: 'bar', label: { es: 'Estabilidad', en: 'Stability' } },
    { hash: 943549884, value: 52, scale: 'bar', label: { es: 'Manejo', en: 'Handling' } },
    { hash: 4188031367, value: 39, scale: 'bar', label: { es: 'Velocidad de recarga', en: 'Reload Speed' } },
    { hash: 1931675084, value: 39, scale: 'bar', label: { es: 'Munición generada', en: 'Ammo Generation' } },
    { hash: 1345609583, value: 77, scale: 'bar', label: { es: 'Asistencia de apuntado', en: 'Aim Assistance' } },
    { hash: 2714457168, value: 22, scale: 'bar', label: { es: 'Eficacia en el aire', en: 'Airborne Effectiveness' } },
    { hash: 2715839340, value: 97, scale: 'number', label: { es: 'Direc. de retroceso', en: 'Recoil Direction' } },
    { hash: 3555269338, value: 13, scale: 'number', label: { es: 'Zoom', en: 'Zoom' } },
    { hash: 4284893193, value: 140, scale: 'number', label: { es: 'Disparos por minuto', en: 'Rounds Per Minute' } },
    { hash: 3871231066, value: 13, scale: 'number', label: { es: 'Cargador', en: 'Magazine' } }
  ],
  perks: [
    {
      hash: 1017906546,
      icon: '/common/destiny2_content/icons/7cdc01c76ec4f00b579b8b82feeb1301.png',
      name: { es: 'Poder latente', en: 'Latent Power' },
      description: {
        es: 'Al infligir daño, se acumula Poder latente; los impactos de precisión y los golpes finales acumulan más. Con el poder al máximo, mantén [Alternar acción de arma] para activar Poder desatado, que potencia el arma con una cadencia de disparo y una precisión al disparar sin apuntar mayores, y provoca que los disparos debiliten a los objetivos. Tras unos instantes, se convierte en Poder sobrecogedor, que te inflige daño con el tiempo. Al recargar o enfundar el arma, estos efectos terminan.',
        en: 'Dealing damage builds Latent Power; precision hits and final blows build more. At full power, hold [Alternate Weapon Action] to trigger Unleashed Power, empowering the weapon with increased rate of fire and hip-fire accuracy and causing shots to weaken targets. After a short time, it becomes Overwhelming Power, which deals damage to you over time. Reload or stow the weapon to end these effects.'
      }
    },
    {
      hash: 651256110,
      icon: '/common/destiny2_content/icons/4d251d71f4c2f423771ea7970ac2241a.png',
      name: { es: 'Subida de Poder', en: 'Power Surge' },
      description: {
        es: 'Los impactos rápidos cargan tu siguiente disparo para convertirlo en munición explosiva que inflige más daño y acelera la acumulación de potencia al impactar. Mientras esté potenciada, todos los disparos serán explosivos.',
        en: 'Rapid hits charge your next shot into an explosive round that deals additional damage and accelerates power buildup on hit. While empowered, every shot is explosive.'
      }
    }
  ],
  initialPlugs: [
    {
      hash: 1482024992,
      icon: '/common/destiny2_content/icons/7d1bb6a623f14959a47156ee71acfc3a.png',
      name: { es: 'Bajo calibre', en: 'Smallbore' },
      description: { es: 'Aumenta alcance y estabilidad.', en: 'Increases range and stability.' }
    },
    {
      hash: 3142289711,
      icon: '/common/destiny2_content/icons/d85024478504205359c7fb52dbc4f6b6.png',
      name: { es: 'Munición perfeccionada', en: 'Accurized Rounds' },
      description: { es: 'Aumenta el alcance.', en: 'Increases range.' }
    },
    {
      hash: 1012699414,
      icon: '/common/destiny2_content/icons/02a60561b11d9abee82741981af12a3f.png',
      name: { es: 'Empuñadura pesada', en: 'Heavy Grip' },
      description: { es: 'Aumenta estabilidad; reduce manejo.', en: 'Increases stability; reduces handling.' }
    }
  ],
  catalyst: {
    hash: 4170056386,
    icon: '/common/destiny2_content/icons/ab708fd48be27631d697ebbe775005b0.jpg',
    name: { es: 'Catalizador de Chaquetero', en: 'Turncoat Catalyst' },
    description: {
      es: 'Mejora esta arma a Obra Maestra. Para desbloquear la mejora, derrota objetivos con esta arma.',
      en: 'Upgrades this weapon to a Masterwork. Defeat targets with this weapon to unlock the upgrade.'
    }
  },
  localized: {
    es: {
      name: 'Chaquetero',
      type: 'Cañón de mano',
      tier: 'Excepcional',
      damage: 'Vacío',
      ammo: 'Munición principal',
      flavor: 'Aprieta el gatillo. Sacia tu apetito.',
      source: 'Pase de recompensas',
      lore: `Traidor. Traidor incorregible.

"Cállate", musitó Churnbower. Cerró el puño en torno al asa de la funda del arma, como si quisiera asfixiar la pesadilla que se ocultaba en su interior.

¿Te arrepientes? Ya es tarde: estoy dentro de tu cabeza, Churnbower. PUEDO DECIR LO QUE QUIERA.

Churnbower tropezó y se llevó la mano vendada y ensangrentada a la cabeza.

El calor que sientes en las venas soy yo. Tú me has devuelto la vida. Ya no puedes deshacerte de mí.

"Cállate".

Una técnica se le acercó: "Director, ¿te encuentras bien?".

"Vuelve a tu puesto", le bufó. "O te abro un expediente". A ella le cambió la cara y luego su expresión dio paso al enfado. Los otros técnicos asistieron con sorpresa y curiosidad al exabrupto.

¡Menuda escenita! ¿Cuál de ellos le dirá a nuestro Señor lo que has hecho?

Churnbower sentía que le latía la herida de la mano. "Basta", gimió. Unos glifos invadieron su campo de visión, como un eco de las horrendas marcas que había grabado en su arma. Soltó un quejido.

Hazme otra ofrenda: libérame. Empúñame y aniquilaré a todos esos cotillas.

Churnbower ignoró la voz del arma y las oleadas de náuseas y ansiedad. Tenía que ser valiente. Se paró frente a la estación de contenedores de seguridad a la espera de un carro que llegaba zumbando levemente; uno de los cargueros de distribución de Tex Mecánica con los envíos del día. Dejó el arma en un contenedor, cerró la tapa e introdujo el nombre del destinatario: el comandante Zavala.

¡Vaya, vaya! ¡Empieza a correr, traidor!

El carro salió deslizándose. El arma se echó a reír.`
    },
    en: {
      name: 'Turncoat',
      type: 'Hand Cannon',
      tier: 'Exotic',
      damage: 'Void',
      ammo: 'Primary ammo',
      flavor: 'Pull the trigger. Feed your appetite.',
      source: 'Rewards Pass',
      lore: `Traitor. Irredeemable traitor.

"Shut up," Churnbower muttered. He clutched the handle of the weapon case tight, as if to choke the nightmare hidden inside.

Having regrets? Too late. I'm in your mind, Churnbower. I CAN SAY WHAT I WANT.

Churnbower stumbled, snatching his bandaged, bloody hand to his head.

That heat in your veins is me. You brought me to life. Can't get me out now.

"Shut up."

A tech approached him. "Director, are you OK?"

"Get back to your station," Churnbower snapped at her. "Or I'll write you up." Her face fell, concern replaced by anger. Other technicians looked over at the sudden outburst with surprise, curiosity.

You've caused a scene! Which of them will tell our Lord what you have done?

Churnbower's wounded hand throbbed. "No more," he moaned. Glyphs squirmed across his field of vision, echoing the hideous markings he had etched across this weapon. He whimpered.

Tithe to me again: Free me. Wield me and I will rid you of those gossiping mouths.

Churnbower ignored the weapon's voice, the waves of anxious nausea. He had to be brave. He stood before the banks of secure bins waiting on a softly humming cart, one of Tex Mechanica's distribution barges loaded with the day's shipments. He placed the weapon case in a bin, closed the lid, and punched in the recipient: Commander Zavala.

Oh well! Start running, traitor.

The cart slid away. The weapon began to laugh.`
    }
  }
};

export function getItem(hash) {
  return [turncoat, perfectParadox].find((item) => item.hash === Number(hash)) ?? null;
}
