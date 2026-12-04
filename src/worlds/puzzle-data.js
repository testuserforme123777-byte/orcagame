/**
 * Interactive puzzle definitions for campaign levels 1–9.
 * Coordinates are world-space device centres in the authored 4,800px level.
 * Values are deliberately data-driven so the runtime can validate and persist them.
 */
const device = (id, type, x, y, label, extra = {}) => ({ id, type, x, y, label, ...extra });
const all = (...ids) => ids.map(deviceId => ({ deviceId, value: true }));
const beamNormals = (target, normal) => Array.from({ length: 4 }, (_, index) => index === target ? normal : { x: 1, y: 0 });

export const PUZZLE_LEVELS = Object.freeze({
  1: {
    id: 'living-reef', title: 'Awaken the Reef Gate',
    gateTarget: { x: 4460, y: 360 },
    gates: [{
      id: 'upper-reef-seal', x: 1240, y: 48, w: 52, h: 432,
      when: { deviceId: 'bubble-vent', value: true }
    }],
    schools: [{
      id: 'reef-companion-school', x: 620, y: 326, speed: 210,
      followPlayerAfterDevice: 'outer-bud', followSpeed: 230,
      followDistance: 108, followHeight: -14
    }],
    devices: [
      device('outer-bud', 'activate', 620, 385, 'Outer coral bud'),
      device('bubble-vent', 'activate', 850, 430, 'Wake the bubble gate', {
        requiresDevices: [{ deviceId: 'outer-bud', value: true }],
        blockedHint: 'Awaken the first coral bloom before opening the upper reef passage.'
      }),
      device('shell-organism', 'activate', 1510, 260, 'Open the shell nursery', {
        requiresDevices: [{ deviceId: 'bubble-vent', value: true }],
        blockedHint: 'Open the bubble gate to enter the upper reef grotto.'
      }),
      device('nursery-bud', 'activate', 2130, 395, 'Nursery coral bud'),
      device('reef-anemone', 'activate', 3020, 255, 'Wake the reef anemone'),
      device('gate-bud', 'activate', 3900, 375, 'Final coral bud')
    ],
    currents: [
      { x: 680, y: 245, w: 760, h: 180, vx: 82, vy: -18, surfMultiplier: 1.28, when: { deviceId: 'outer-bud', value: true } },
      { x: 1540, y: 250, w: 520, h: 190, vx: 62, vy: 24, surfMultiplier: 1.28, when: { deviceId: 'shell-organism', value: true } },
      { x: 2170, y: 245, w: 770, h: 190, vx: 88, vy: -18, surfMultiplier: 1.28, when: { deviceId: 'nursery-bud', value: true } },
      { x: 3070, y: 250, w: 760, h: 190, vx: 66, vy: 24, surfMultiplier: 1.28, when: { deviceId: 'reef-anemone', value: true } }
    ],
    required: all('outer-bud', 'bubble-vent', 'shell-organism', 'nursery-bud', 'reef-anemone', 'gate-bud')
  },
  2: {
    id: 'anemone-gardens', title: 'Illuminate the Garden Lantern',
    sequence: ['blue-anemone', 'crosscurrent-anemone', 'hollow-anemone'],
    devices: [
      device('blue-anemone', 'activate', 700, 390, 'Blue basin anemone'),
      device('crosscurrent-anemone', 'activate', 2100, 255, 'Crosscurrent anemone'),
      device('hollow-anemone', 'activate', 3300, 390, 'Lantern hollow anemone'),
      device('garden-shell-weight', 'move', 2870, 430, 'Push the pearl shell onto the reef plate', {
        positions: 3, target: 2, pushable: true, w: 60, h: 46,
        bounds: { minX: 2850, maxX: 3090, minY: 400, maxY: 455 },
        stops: [{ x: 2870, y: 430 }, { x: 2970, y: 430 }, { x: 3070, y: 430 }],
        requiresDevices: [{ deviceId: 'crosscurrent-anemone', value: true }],
        blockedHint: 'Wake the crosscurrent anemone before pushing the pearl shell.'
      }),
      device('shell-plate', 'plate', 3070, 430, 'Pearl-shell pressure plate', {
        w: 96, h: 48, linkedObject: 'garden-shell-weight'
      }),
      device('garden-lantern', 'activate', 4100, 270, 'Light the garden lantern', {
        requiresSequence: true,
        requiresDevices: [{ deviceId: 'shell-plate', value: true }],
        blockedHint: 'Push the pearl shell onto its plate to open the lantern current.'
      })
    ],
    schools: [{
      id: 'glowfish-school', x: 430, y: 320, speed: 145,
      route: [{ x: 700, y: 390 }, { x: 2100, y: 255 }, { x: 3070, y: 430 }, { x: 3300, y: 390 }, { x: 4100, y: 270 }],
      routeDevices: ['blue-anemone', 'crosscurrent-anemone', 'shell-plate', 'hollow-anemone', 'garden-lantern']
    }],
    currents: [{ x: 3140, y: 330, w: 330, h: 140, vx: 170, vy: -90, surfMultiplier: 1.24, when: { deviceId: 'shell-plate', value: true } }],
    required: [
      ...all('blue-anemone', 'crosscurrent-anemone', 'hollow-anemone', 'garden-lantern'),
      { deviceId: 'garden-shell-weight', value: 2 },
      { deviceId: 'shell-plate', value: true }
    ]
  },
  3: {
    id: 'heart-of-the-reef', title: 'Restore the Three Reef Hearts', sonarRange: 800,
    schools: [{
      id: 'reef-heart-companion-school', x: 820, y: 205, speed: 210,
      followPlayerAfterDevice: 'tide-heart', followSpeed: 230,
      followDistance: 108, followHeight: -14
    }],
    devices: [
      device('tide-heart', 'activate', 820, 260, 'Tide heart'),
      device('glow-heart', 'activate', 2250, 390, 'Glow heart'),
      device('deep-echo-shell', 'activate', 3200, 340, 'Hidden echo shell', {
        hidden: true,
        requiresDevices: [
          { deviceId: 'tide-heart', value: true },
          { deviceId: 'glow-heart', value: true }
        ],
        blockedHint: 'Restore the Tide Heart and Glow Heart before awakening the echo shell.'
      }),
      device('root-heart', 'activate', 3650, 265, 'Root heart', {
        requiresDevices: [{ deviceId: 'deep-echo-shell', value: true }],
        blockedHint: 'Use sonar to reveal and awaken the hidden echo shell first.'
      })
    ],
    currents: [{ x: 2420, y: 300, w: 800, h: 170, vx: 105, vy: -12, surfMultiplier: 1.3, when: { deviceId: 'glow-heart', value: true } }],
    required: all('tide-heart', 'glow-heart', 'deep-echo-shell', 'root-heart'),
    bossWeakness: { label: 'Coral Warden core', windowMs: 2200 }
  },
  4: {
    id: 'forgotten-entrance', title: 'Align the Guardian Mirrors',
    devices: [
      device('forecourt-mirror', 'rotate', 760, 340, 'Forecourt statue', {
        target: 1,
        requiresDevices: [{ deviceId: 'forecourt-magnetic-cradle', value: true }],
        blockedHint: 'Use the magnetic coil to seat the iron relic in the forecourt cradle first.'
      }),
      device('gallery-mirror', 'rotate', 2180, 340, 'Gallery mirror', { target: 3 }),
      device('court-mirror', 'rotate', 3630, 340, 'Guardian statue', { target: 2 }),
      device('forecourt-magnet', 'polarity', 1100, 230, 'Switch the forecourt magnetic coil', {
        initial: 0, optionalOnRestore: true
      }),
      device('forecourt-iron-relic', 'move', 2050, 420, 'Guide the iron relic to the cradle', {
        positions: 2, target: 1, pushable: true, magnetic: true, optionalOnRestore: true,
        w: 52, h: 38,
        bounds: { minX: 1500, maxX: 2100, minY: 380, maxY: 445 },
        stops: [{ x: 2050, y: 420 }, { x: 1650, y: 420 }]
      }),
      device('forecourt-magnetic-cradle', 'plate', 1650, 420, 'Forecourt iron cradle', {
        w: 132, h: 68, linkedObject: 'forecourt-iron-relic',
        optionalOnRestore: true
      }),
      device('forecourt-prism', 'receiver', 1450, 340, 'Forecourt prism', { external: true }),
      device('gallery-prism', 'receiver', 2870, 340, 'Gallery prism', { external: true }),
      device('guardian-prism', 'receiver', 4320, 340, 'Guardian prism', { external: true })
    ],
    magneticFields: [{
      id: 'forecourt-relic-field', controllerDeviceId: 'forecourt-magnet',
      x: 1650, y: 420, radius: 700, strength: 220,
      objectIds: ['forecourt-iron-relic']
    }],
    lightNetwork: {
      maxBounces: 2,
      sources: [
        { id: 'forecourt-lantern', x: 180, y: 235, direction: { x: 580, y: 105 }, maxDistance: 1800 },
        { id: 'gallery-lantern', x: 1600, y: 235, direction: { x: 580, y: 105 }, maxDistance: 1800 },
        { id: 'court-lantern', x: 3050, y: 235, direction: { x: 580, y: 105 }, maxDistance: 1800 }
      ],
      mirrors: [
        { deviceId: 'forecourt-mirror', x: 760, y: 340, radius: 26, normals: [{ x: 1, y: 0 }, { x: -0.089, y: 0.996 }, { x: 0.707, y: 0.707 }, { x: 0.707, y: -0.707 }] },
        { deviceId: 'gallery-mirror', x: 2180, y: 340, radius: 26, normals: [{ x: 1, y: 0 }, { x: 0.707, y: 0.707 }, { x: 0.707, y: -0.707 }, { x: -0.089, y: 0.996 }] },
        { deviceId: 'court-mirror', x: 3630, y: 340, radius: 26, normals: [{ x: 1, y: 0 }, { x: 0.707, y: 0.707 }, { x: -0.089, y: 0.996 }, { x: 0.707, y: -0.707 }] }
      ],
      receivers: [
        { id: 'forecourt-prism', x: 1450, y: 340, radius: 28 },
        { id: 'gallery-prism', x: 2870, y: 340, radius: 28 },
        { id: 'guardian-prism', x: 4320, y: 340, radius: 28 }
      ]
    },
    required: [
      { deviceId: 'forecourt-magnet', value: 1 },
      { deviceId: 'forecourt-iron-relic', value: 1 },
      { deviceId: 'forecourt-magnetic-cradle', value: true },
      { deviceId: 'forecourt-mirror', value: 1 },
      { deviceId: 'gallery-mirror', value: 3 },
      { deviceId: 'court-mirror', value: 2 },
      { deviceId: 'forecourt-prism', value: true },
      { deviceId: 'gallery-prism', value: true },
      { deviceId: 'guardian-prism', value: true }
    ]
  },
  5: {
    id: 'flooded-archives', title: 'Restore Power to the Archive Lift',
    devices: [
      device('reservoir-gate', 'toggle', 720, 340, 'Lower reservoir sluice'),
      device('west-current-gate', 'toggle', 1900, 340, 'West current valve'),
      device('east-waterwheel-gate', 'toggle', 3050, 340, 'East waterwheel sluice', {
        requiresDevices: [{ deviceId: 'archive-magnetic-cradle', value: true }],
        blockedHint: 'Use the magnetic repeller to carry the iron relic into its cradle before opening the waterwheel sluice.'
      }),
      device('archive-weight', 'move', 3860, 350, 'Push the stone weight into the east current', { positions: 3, target: 2, pushable: true, w: 48, h: 38, bounds: { minX: 3800, maxX: 4280, minY: 300, maxY: 420 }, stops: [{ x: 3860, y: 350 }, { x: 4050, y: 350 }, { x: 4250, y: 350 }] }),
      device('archive-cradle', 'plate', 4250, 350, 'Archive pressure cradle', { w: 90, h: 42, linkedObject: 'archive-weight' }),
      device('archive-polarity-control', 'polarity', 3250, 220, 'Switch the archive magnetic polarity', {
        initial: 0, optionalOnRestore: true
      }),
      device('archive-iron-relic', 'move', 3000, 350, 'Guide the iron relic against the current', {
        positions: 2, target: 1, pushable: true, magnetic: true, optionalOnRestore: true,
        w: 52, h: 38,
        bounds: { minX: 2600, maxX: 3060, minY: 305, maxY: 420 },
        stops: [{ x: 3000, y: 350 }, { x: 2600, y: 350 }]
      }),
      device('archive-magnetic-cradle', 'plate', 2600, 350, 'Archive magnetic cradle', {
        w: 126, h: 66, linkedObject: 'archive-iron-relic', optionalOnRestore: true
      })
    ],
    magneticFields: [{
      id: 'archive-relic-field', controllerDeviceId: 'archive-polarity-control',
      x: 3150, y: 350, radius: 760, strength: 210,
      objectIds: ['archive-iron-relic'],
      when: { deviceId: 'west-current-gate', value: true }
    }],
    currents: [
      { x: 1050, y: 285, w: 760, h: 170, vx: 115, vy: 0, when: { deviceId: 'reservoir-gate', value: true } },
      { x: 1950, y: 285, w: 760, h: 170, vx: -130, vy: 0, when: { deviceId: 'west-current-gate', value: true } },
      { x: 2850, y: 285, w: 720, h: 170, vx: 145, vy: 0, when: { deviceId: 'east-waterwheel-gate', value: true } },
      { x: 4000, y: 280, w: 280, h: 175, vx: 130, vy: 0, when: { deviceId: 'east-waterwheel-gate', value: true } }
    ],
    required: [
      { deviceId: 'reservoir-gate', value: true },
      { deviceId: 'west-current-gate', value: true },
      { deviceId: 'archive-polarity-control', value: 2 },
      { deviceId: 'archive-iron-relic', value: 1 },
      { deviceId: 'archive-magnetic-cradle', value: true },
      { deviceId: 'east-waterwheel-gate', value: true },
      { deviceId: 'archive-weight', value: 2 },
      { deviceId: 'archive-cradle', value: true }
    ]
  },
  6: {
    id: 'colossus-sanctuary', title: 'Awaken the Colossus',
    devices: [
      device('weight-gallery', 'move', 850, 345, 'Set the sanctuary weight', { positions: 2, target: 1, pushable: true, w: 52, h: 42, bounds: { minX: 800, maxX: 1150, minY: 300, maxY: 420 }, stops: [{ x: 850, y: 345 }, { x: 1150, y: 345 }] }),
      device('colossus-pressure-plate', 'plate', 1150, 345, 'Colossus pressure plate', { w: 96, h: 44, linkedObject: 'weight-gallery' }),
      device('observatory-mirror', 'rotate', 2300, 330, 'Focus the observatory mirror', {
        target: 2,
        requiresDevices: [{ deviceId: 'colossus-core-cradle-east', value: true }],
        blockedHint: 'Use attraction and repulsion to move the magnetic core through both sanctuary cradles first.'
      }),
      device('colossus-prism', 'receiver', 2800, 330, 'Colossus prism', { external: true }),
      device('engine-valve-a', 'toggle', 3400, 340, 'Open the first pressure valve'),
      device('engine-valve-b', 'toggle', 3900, 340, 'Open the second pressure valve'),
      device('colossus-attractor', 'polarity', 1200, 230, 'Set the western coil to attract', {
        initial: 0, optionalOnRestore: true
      }),
      device('colossus-repeller', 'polarity', 2850, 230, 'Set the eastern coil to repel', {
        initial: 0, optionalOnRestore: true,
        requiresDevices: [{ deviceId: 'colossus-core-cradle-west', value: true }],
        blockedHint: 'Attract the magnetic core into the western cradle before activating the repeller.'
      }),
      device('colossus-magnetic-core', 'move', 2200, 350, 'Move the magnetic core between the cradles', {
        positions: 3, target: 2, pushable: true, magnetic: true, optionalOnRestore: true,
        w: 54, h: 42,
        bounds: { minX: 1750, maxX: 2350, minY: 300, maxY: 420 },
        stops: [{ x: 2200, y: 350 }, { x: 1800, y: 350 }, { x: 2350, y: 350 }]
      }),
      device('colossus-core-cradle-west', 'plate', 1800, 350, 'Western magnetic cradle', {
        w: 112, h: 62, linkedObject: 'colossus-magnetic-core', optionalOnRestore: true
      }),
      device('colossus-core-cradle-east', 'plate', 2350, 350, 'Eastern magnetic cradle', {
        w: 112, h: 62, linkedObject: 'colossus-magnetic-core', optionalOnRestore: true
      })
    ],
    magneticFields: [
      {
        id: 'colossus-west-attractor', controllerDeviceId: 'colossus-attractor',
        x: 1800, y: 350, radius: 650, strength: 200,
        objectIds: ['colossus-magnetic-core'],
        when: { deviceId: 'colossus-core-cradle-west', value: false }
      },
      {
        id: 'colossus-east-repeller', controllerDeviceId: 'colossus-repeller',
        x: 1450, y: 350, radius: 1200, strength: 230,
        objectIds: ['colossus-magnetic-core'],
        when: { deviceId: 'colossus-core-cradle-west', value: true }
      }
    ],
    lightNetwork: {
      sources: [{ id: 'observatory-lantern', x: 1750, y: 205, direction: { x: 550, y: 125 }, maxDistance: 1800 }],
      mirrors: [{ deviceId: 'observatory-mirror', x: 2300, y: 330, radius: 26, normals: beamNormals(2, { x: -0.11, y: 0.994 }) }],
      receivers: [{ id: 'colossus-prism', x: 2800, y: 330, radius: 28 }]
    },
    currents: [
      { x: 3220, y: 280, w: 500, h: 175, vx: 90, vy: -12, when: { deviceId: 'engine-valve-a', value: true } },
      { x: 3720, y: 280, w: 500, h: 175, vx: 105, vy: 12, when: { deviceId: 'engine-valve-b', value: true } }
    ],
    required: [
      { deviceId: 'colossus-attractor', value: 1 },
      { deviceId: 'colossus-core-cradle-west', value: true },
      { deviceId: 'colossus-repeller', value: 2 },
      { deviceId: 'colossus-magnetic-core', value: 2 },
      { deviceId: 'colossus-core-cradle-east', value: true },
      { deviceId: 'weight-gallery', value: 1 },
      { deviceId: 'colossus-pressure-plate', value: true },
      { deviceId: 'observatory-mirror', value: 2 },
      { deviceId: 'colossus-prism', value: true },
      { deviceId: 'engine-valve-a', value: true },
      { deviceId: 'engine-valve-b', value: true }
    ],
    bossWeakness: { label: 'Colossus rune core', windowMs: 1800 }
  },
  7: {
    id: 'echo-caverns', title: 'Activate the Three Echo Beacons',
    sonarRange: 760,
    devices: [
      device('mouth-beacon', 'activate', 760, 340, 'Mouth echo receiver', { hidden: true }),
      device('gallery-beacon', 'activate', 2220, 335, 'Resonance gallery receiver', { hidden: true }),
      device('vault-beacon', 'activate', 3820, 330, 'Beacon vault receiver', { hidden: true }),
      device('resonant-crystal', 'move', 1700, 445, 'Move the resonant crystal into the relay notch', {
        positions: 2, target: 1, pushable: true, resonant: true, optionalOnRestore: true, w: 48, h: 38,
        bounds: { minX: 1700, maxX: 1900, minY: 420, maxY: 455 },
        stops: [{ x: 1700, y: 445 }, { x: 1900, y: 445 }]
      })
    ],
    echoSurfaces: [
      { id: 'cavern-stone-return', x: 900, y: 255, w: 90, h: 150, material: 'stone' },
      { id: 'resonance-hollow-return', x: 1120, y: 250, w: 120, h: 160, material: 'hollow' },
      { id: 'sound-absorbing-wall', x: 1940, y: 270, w: 70, h: 140, material: 'absorbing' }
    ],
    echoRelays: [{ id: 'gallery-crystal-relay', deviceId: 'resonant-crystal', receiverIds: ['gallery-beacon'], range: 760 }],
    required: [
      { deviceId: 'mouth-beacon', value: true },
      { deviceId: 'gallery-beacon', value: true },
      { deviceId: 'vault-beacon', value: true },
      { deviceId: 'resonant-crystal', value: 1 }
    ]
  },
  8: {
    id: 'vent-labyrinth', title: 'Stabilize the Rift Gate', sonarRange: 820,
    echoSurfaces: [
      { id: 'vent-maze-basalt', x: 1020, y: 250, w: 110, h: 160, material: 'absorbing' },
      { id: 'vent-hollow-channel', x: 1540, y: 245, w: 140, h: 155, material: 'hollow' },
      { id: 'regulator-stone-return', x: 2860, y: 255, w: 100, h: 145, material: 'stone' }
    ],
    devices: [
      device('basalt-baffle-a', 'rotate', 780, 340, 'First basalt baffle', { target: 1 }),
      device('basalt-baffle-b', 'rotate', 2180, 340, 'Second basalt baffle', { target: 3 }),
      device('crystal-regulator', 'activate', 3300, 330, 'Activate the crystal regulator'),
      device('rift-vent', 'rotate', 4080, 340, 'Final vent deflector', { target: 2 })
    ],
    currents: [
      { x: 560, y: 280, w: 850, h: 180, vx: 110, vy: 0, when: { deviceId: 'basalt-baffle-a', value: 1 } },
      { x: 1850, y: 280, w: 850, h: 180, vx: -120, vy: 0, when: { deviceId: 'basalt-baffle-b', value: 3 } },
      { x: 3000, y: 280, w: 850, h: 180, vx: 135, vy: 0, when: { deviceId: 'crystal-regulator', value: true } }
    ],
    required: [
      { deviceId: 'basalt-baffle-a', value: 1 },
      { deviceId: 'basalt-baffle-b', value: 3 },
      { deviceId: 'crystal-regulator', value: true },
      { deviceId: 'rift-vent', value: 2 }
    ]
  },
  9: {
    id: 'rift-below', title: 'Stabilize the Three Rift Anchors', sonarRange: 860,
    devices: [
      device('echo-anchor', 'activate', 900, 335, 'Echo anchor'),
      device('current-anchor', 'activate', 2300, 455, 'Current anchor', { hidden: true }),
      device('light-anchor', 'activate', 3700, 335, 'Light anchor'),
      device('rift-resonant-crystal', 'move', 1800, 335, 'Move the rift crystal below the sound wall', {
        positions: 2, target: 1, pushable: true, resonant: true, optionalOnRestore: true, w: 48, h: 38,
        bounds: { minX: 1800, maxX: 1920, minY: 335, maxY: 465 },
        stops: [{ x: 1800, y: 335 }, { x: 1920, y: 455 }]
      })
    ],
    echoSurfaces: [
      { id: 'rift-solid-return', x: 1120, y: 250, w: 100, h: 150, material: 'stone' },
      { id: 'rift-hollow-return', x: 1540, y: 250, w: 130, h: 155, material: 'hollow' },
      { id: 'rift-sound-wall', x: 2040, y: 255, w: 80, h: 165, material: 'absorbing' }
    ],
    echoRelays: [{ id: 'rift-anchor-relay', deviceId: 'rift-resonant-crystal', receiverIds: ['current-anchor'], range: 860 }],
    required: [
      { deviceId: 'echo-anchor', value: true },
      { deviceId: 'current-anchor', value: true },
      { deviceId: 'light-anchor', value: true },
      { deviceId: 'rift-resonant-crystal', value: 1 }
    ],
    bossWeakness: { label: 'Abyss Emperor echo core', windowMs: 1500 }
  },
  10: {
    id: 'tangled-forest', title: 'Open the Three Root Gates',
    sequence: ['seedling-bud', 'side-root-switch'],
    companions: [{ id: 'kelp-sprite', x: 420, y: 250, speed: 190, followDistance: 96, commandRadius: 118, recoverDistance: 1450, bounds: { minX: 280, maxX: 4550, minY: 190, maxY: 470 }, recovery: { x: 420, y: 250 }, tasks: [{ deviceId: 'heart-root-gate', range: 48 }] }],
    devices: [
      device('seedling-bud', 'activate', 540, 340, 'Wake the seedling bud'),
      device('kelp-fan', 'rotate', 1370, 330, 'Turn the kelp fan', {
        target: 1, requiresDevices: [{ deviceId: 'seedling-bud', value: true }],
        blockedHint: 'Wake the seedling bud before turning the kelp fan.'
      }),
      device('side-root-switch', 'activate', 2350, 340, 'Activate the side-root switch', {
        requiresDevices: [{ deviceId: 'kelp-fan', value: 1 }],
        blockedHint: 'Turn the kelp fan to open the root current first.'
      }),
      device('heart-root-gate', 'activate', 3910, 340, 'Open the heart root gate', {
        requiresSequence: true, requiresDevices: [{ deviceId: 'kelp-fan', value: 1 }],
        blockedHint: 'Open the kelp fan route and activate the side-root switch first.'
      })
    ],
    currents: [
      { x: 920, y: 270, w: 720, h: 190, vx: 105, vy: -18, when: { deviceId: 'kelp-fan', value: 1 } },
      { x: 1640, y: 270, w: 520, h: 190, vx: 90, vy: 12, when: { deviceId: 'kelp-fan', value: 1 } },
      { x: 2400, y: 270, w: 1320, h: 190, vx: 92, vy: -6, when: { deviceId: 'side-root-switch', value: true } }
    ],
    required: [
      { deviceId: 'seedling-bud', value: true },
      { deviceId: 'kelp-fan', value: 1 },
      { deviceId: 'side-root-switch', value: true },
      { deviceId: 'heart-root-gate', value: true }
    ]
  },
  11: {
    id: 'spore-gardens', title: 'Wake the Mooncap Bloom',
    sequence: ['amber-spore-bell', 'teal-spore-bell', 'violet-spore-bell'],
    companions: [{ id: 'spore-sprite', x: 340, y: 245, speed: 200, followDistance: 102, commandRadius: 118, recoverDistance: 1500, bounds: { minX: 240, maxX: 4580, minY: 180, maxY: 470 }, recovery: { x: 340, y: 245 }, tasks: [{ deviceId: 'central-bloom', range: 48 }] }],
    devices: [
      device('amber-spore-bell', 'activate', 520, 340, 'Amber spore bell'),
      device('teal-spore-bell', 'activate', 1710, 330, 'Teal spore bell'),
      device('crosswind-fan', 'rotate', 2200, 330, 'Align the crosswind fan', {
        target: 1, requiresDevices: [{ deviceId: 'teal-spore-bell', value: true }],
        blockedHint: 'Activate the teal spore bell before aligning the crosswind fan.'
      }),
      device('violet-spore-bell', 'activate', 3020, 335, 'Violet spore bell', {
        requiresDevices: [{ deviceId: 'crosswind-fan', value: 1 }],
        blockedHint: 'Align the crosswind fan to carry the glowfish to the violet bell.'
      }),
      device('mooncap-frond', 'toggle', 3650, 340, 'Fold back the mooncap frond', {
        requiresDevices: [
          { deviceId: 'violet-spore-bell', value: true },
          { deviceId: 'crosswind-fan', value: 1 }
        ],
        blockedHint: 'Restore all three spore bells and align the crosswind fan first.'
      }),
      device('central-bloom', 'activate', 4200, 320, 'Wake the central bloom', {
        requiresSequence: true, requiresDevices: [{ deviceId: 'mooncap-frond', value: true }],
        blockedHint: 'Fold back the mooncap frond after restoring the bells.'
      })
    ],
    schools: [{
      id: 'spore-glowfish',
      x: 330,
      y: 270,
      speed: 150,
      route: [
        { x: 520, y: 340 },
        { x: 1710, y: 330 },
        { x: 2200, y: 330 },
        { x: 3020, y: 335 },
        { x: 3650, y: 340 },
        { x: 4200, y: 320 }
      ],
      routeDevices: [
        'amber-spore-bell', 'teal-spore-bell', 'crosswind-fan',
        'violet-spore-bell', 'mooncap-frond', 'central-bloom'
      ]
    }],
    currents: [
      { x: 1900, y: 270, w: 800, h: 190, vx: 125, vy: 0, when: { deviceId: 'crosswind-fan', value: 1 } }
    ],
    required: [
      { deviceId: 'amber-spore-bell', value: true },
      { deviceId: 'teal-spore-bell', value: true },
      { deviceId: 'violet-spore-bell', value: true },
      { deviceId: 'crosswind-fan', value: 1 },
      { deviceId: 'mooncap-frond', value: true },
      { deviceId: 'central-bloom', value: true }
    ]
  },
  12: {
    id: 'kelp-cathedral', title: 'Restore the Three Root Pillars',
    sequence: ['spore-pillar-a', 'spore-pillar-b', 'spore-pillar-c'],
    companions: [{ id: 'cathedral-sprite', x: 320, y: 245, speed: 195, followDistance: 98, commandRadius: 118, recoverDistance: 1500, bounds: { minX: 240, maxX: 4580, minY: 180, maxY: 470 }, recovery: { x: 320, y: 245 }, tasks: [{ deviceId: 'root-current-switch', range: 48 }] }],
    devices: [
      device('root-current-switch', 'activate', 3040, 330, 'Ask the kelp sprite to open the seed-stone current'),
      device('tide-valve', 'toggle', 470, 340, 'Open the tide pillar valve'),
      device('tide-deflector', 'rotate', 1010, 330, 'Align the tide deflector', {
        target: 1, requiresDevices: [{ deviceId: 'tide-valve', value: true }],
        blockedHint: 'Open the tide valve before adjusting the deflector.'
      }),
      device('tide-receiver', 'receiver', 1580, 330, 'Tide pillar light receiver', { external: true }),
      device('spore-pillar-a', 'activate', 1980, 340, 'First spore pillar', {
        requiresDevices: [{ deviceId: 'tide-receiver', value: true }],
        blockedHint: 'Focus the tide deflector until its beam lights the receiver.'
      }),
      device('spore-pillar-b', 'activate', 2300, 340, 'Second spore pillar'),
      device('spore-pillar-c', 'activate', 2610, 340, 'Third spore pillar'),
      device('root-seed-stone', 'move', 3190, 350, 'Push the seed stone into its root cradle', {
        positions: 2, target: 1, pushable: true, w: 52, h: 42,
        bounds: { minX: 3140, maxX: 3470, minY: 300, maxY: 420 },
        stops: [{ x: 3190, y: 350 }, { x: 3470, y: 350 }],
        requiresDevices: [
          { deviceId: 'spore-pillar-a', value: true },
          { deviceId: 'spore-pillar-b', value: true },
          { deviceId: 'spore-pillar-c', value: true }
        ],
        blockedHint: 'Restore all three root pillars before moving the seed stone.'
      }),
      device('root-cradle', 'plate', 3470, 350, 'Root pillar pressure cradle', {
        w: 104, h: 54, linkedObject: 'root-seed-stone'
      })
    ],
    lightNetwork: {
      sources: [{ id: 'tide-lantern', x: 470, y: 205, direction: { x: 540, y: 125 }, maxDistance: 1800 }],
      mirrors: [{
        deviceId: 'tide-deflector', x: 1010, y: 330, radius: 26,
        normals: beamNormals(1, { x: -0.114, y: 0.994 })
      }],
      receivers: [{ id: 'tide-receiver', x: 1580, y: 330, radius: 28 }]
    },
    currents: [
      { x: 620, y: 270, w: 1050, h: 190, vx: 115, vy: -8, when: { deviceId: 'tide-valve', value: true } },
      { x: 3120, y: 290, w: 390, h: 125, vx: 68, vy: 0, when: { deviceId: 'root-current-switch', value: true } }
    ],
    required: [
      { deviceId: 'tide-valve', value: true },
      { deviceId: 'tide-deflector', value: 1 },
      { deviceId: 'tide-receiver', value: true },
      { deviceId: 'spore-pillar-a', value: true },
      { deviceId: 'spore-pillar-b', value: true },
      { deviceId: 'spore-pillar-c', value: true },
      { deviceId: 'root-seed-stone', value: 1 },
      { deviceId: 'root-cradle', value: true }
    ],
    bossWeakness: { label: 'Kelp Guardian heart', windowMs: 2200 }
  },
  13: {
    id: 'frozen-labyrinth', title: 'Align the Iceflow Mirrors', sonarRange: 900,
    devices: [
      device('shore-mirror', 'rotate', 700, 340, 'Shore ice mirror', { target: 1 }),
      device('blue-mirror', 'rotate', 2130, 335, 'Blue cavern mirror', {
        target: 3, requiresDevices: [{ deviceId: 'shore-prism', value: true }],
        blockedHint: 'Light the shore prism before turning the blue cavern mirror.'
      }),
      device('hidden-frost-receiver', 'activate', 2820, 330, 'Hidden frost receiver', {
        hidden: true,
        requiresDevices: [
          { deviceId: 'shore-mirror', value: 1 },
          { deviceId: 'shore-prism', value: true },
          { deviceId: 'blue-mirror', value: 3 },
          { deviceId: 'frost-prism', value: true }
        ],
        blockedHint: 'Align both ice mirrors and light the frost prism before activating the receiver.'
      }),
      device('aurora-mirror', 'rotate', 3980, 335, 'Aurora mirror', { target: 2, requiresDevices: [{ deviceId: 'hidden-frost-receiver', value: true }], blockedHint: 'Activate the frost receiver before focusing the aurora mirror.' }),
      device('shore-prism', 'receiver', 1450, 340, 'Shore prism', { external: true }),
      device('frost-prism', 'receiver', 2920, 335, 'Frost prism', { external: true }),
      device('aurora-prism', 'receiver', 4500, 335, 'Aurora prism', { external: true })
    ],
    lightNetwork: {
      sources: [
        { id: 'shore-lantern', x: 180, y: 225, direction: { x: 520, y: 115 }, maxDistance: 1800 },
        { id: 'blue-lantern', x: 1500, y: 225, direction: { x: 630, y: 110 }, maxDistance: 1800 },
        { id: 'aurora-lantern', x: 3000, y: 225, direction: { x: 980, y: 110 }, maxDistance: 1800 }
      ],
      mirrors: [
        { deviceId: 'shore-mirror', x: 700, y: 340, radius: 26, normals: beamNormals(1, { x: -0.107, y: 0.994 }) },
        { deviceId: 'blue-mirror', x: 2130, y: 335, radius: 26, normals: beamNormals(3, { x: -0.085, y: 0.996 }) },
        { deviceId: 'aurora-mirror', x: 3980, y: 335, radius: 26, normals: beamNormals(2, { x: -0.056, y: 0.998 }) }
      ],
      receivers: [
        { id: 'shore-prism', x: 1450, y: 340, radius: 28 },
        { id: 'frost-prism', x: 2920, y: 335, radius: 28 },
        { id: 'aurora-prism', x: 4500, y: 335, radius: 28 }
      ]
    },
    required: [
      { deviceId: 'shore-mirror', value: 1 },
      { deviceId: 'blue-mirror', value: 3 },
      { deviceId: 'hidden-frost-receiver', value: true },
      { deviceId: 'aurora-mirror', value: 2 },
      { deviceId: 'shore-prism', value: true },
      { deviceId: 'frost-prism', value: true },
      { deviceId: 'aurora-prism', value: true }
    ]
  },
  14: {
    id: 'drifting-ice-fields', title: 'Moor the Three Ice Floes',
    devices: [
      device('west-floe', 'move', 900, 345, 'Push the western floe', {
        positions: 2, target: 1, pushable: true, w: 58, h: 48,
        bounds: { minX: 840, maxX: 1220, minY: 300, maxY: 420 },
        stops: [{ x: 900, y: 345 }, { x: 1220, y: 345 }]
      }),
      device('west-mooring', 'plate', 1220, 345, 'Western floe mooring', { w: 112, h: 52, linkedObject: 'west-floe' }),
      device('west-current-valve', 'toggle', 1690, 340, 'Open western crossing current', {
        requiresDevices: [{ deviceId: 'west-mooring', value: true }],
        blockedHint: 'Moor the western floe before opening its crossing current.'
      }),
      device('middle-floe', 'move', 2200, 345, 'Push the middle floe', {
        positions: 2, target: 1, pushable: true, w: 58, h: 48,
        requiresDevices: [{ deviceId: 'west-current-valve', value: true }],
        blockedHint: 'Open the western crossing current before moving the middle floe.',
        bounds: { minX: 2140, maxX: 2520, minY: 300, maxY: 420 },
        stops: [{ x: 2200, y: 345 }, { x: 2520, y: 345 }]
      }),
      device('middle-mooring', 'plate', 2520, 345, 'Middle floe mooring', { w: 112, h: 52, linkedObject: 'middle-floe' }),
      device('middle-current-valve', 'toggle', 2860, 340, 'Open middle crossing current', {
        requiresDevices: [{ deviceId: 'middle-mooring', value: true }],
        blockedHint: 'Moor the middle floe before opening its crossing current.'
      }),
      device('east-floe', 'move', 3500, 345, 'Push the eastern floe', {
        positions: 2, target: 1, pushable: true, w: 58, h: 48,
        requiresDevices: [{ deviceId: 'middle-current-valve', value: true }],
        blockedHint: 'Open the middle crossing current before moving the eastern floe.',
        bounds: { minX: 3440, maxX: 3820, minY: 300, maxY: 420 },
        stops: [{ x: 3500, y: 345 }, { x: 3820, y: 345 }]
      }),
      device('east-mooring', 'plate', 3820, 345, 'Eastern floe mooring', { w: 112, h: 52, linkedObject: 'east-floe' }),
      device('east-current-valve', 'toggle', 4100, 340, 'Open eastern crossing current', {
        requiresDevices: [{ deviceId: 'east-mooring', value: true }],
        blockedHint: 'Moor the eastern floe before opening the final crossing current.'
      })
    ],
    currents: [
      { x: 1280, y: 285, w: 340, h: 175, vx: 90, vy: 0, when: { deviceId: 'west-current-valve', value: true } },
      { x: 2580, y: 285, w: 240, h: 175, vx: 90, vy: 0, when: { deviceId: 'middle-current-valve', value: true } },
      { x: 4180, y: 285, w: 420, h: 175, vx: 100, vy: 0, when: { deviceId: 'east-current-valve', value: true } }
    ],
    required: [
      { deviceId: 'west-floe', value: 1 }, { deviceId: 'west-mooring', value: true }, { deviceId: 'west-current-valve', value: true },
      { deviceId: 'middle-floe', value: 1 }, { deviceId: 'middle-mooring', value: true }, { deviceId: 'middle-current-valve', value: true },
      { deviceId: 'east-floe', value: 1 }, { deviceId: 'east-mooring', value: true }, { deviceId: 'east-current-valve', value: true }
    ]
  },
  16: {
    id: 'pressure-stations', title: 'Equalize the Three Hadal Stations', sonarRange: 900,
    devices: [
      device('north-station-valve', 'toggle', 700, 340, 'Open the north station valve'),
      device('north-deflector', 'rotate', 1450, 335, 'Align the north pressure deflector', {
        target: 2, requiresDevices: [{ deviceId: 'north-station-valve', value: true }],
        blockedHint: 'Open the north station valve before turning the pressure deflector.'
      }),
      device('hidden-sponge-receiver', 'activate', 2500, 330, 'Wake the sponge gallery receiver', {
        hidden: true, requiresDevices: [{ deviceId: 'north-deflector', value: 2 }],
        blockedHint: 'Align the north pressure deflector to send flow into the sponge gallery.'
      }),
      device('lower-lock-valve', 'toggle', 3500, 340, 'Open the lower transit lock', {
        requiresDevices: [{ deviceId: 'hidden-sponge-receiver', value: true }],
        blockedHint: 'Use sonar to find and activate the sponge gallery relay first.'
      }),
      device('transit-relief-wheel', 'rotate', 4250, 330, 'Set the transit relief wheel', {
        target: 1, requiresDevices: [{ deviceId: 'lower-lock-valve', value: true }],
        blockedHint: 'Open the lower transit lock before setting the relief wheel.'
      })
    ],
    currents: [
      { x: 820, y: 280, w: 820, h: 180, vx: 120, vy: 0, when: { deviceId: 'north-deflector', value: 2 } },
      { x: 1900, y: 280, w: 820, h: 180, vx: 105, vy: 0, when: { deviceId: 'hidden-sponge-receiver', value: true } },
      { x: 3000, y: 280, w: 900, h: 180, vx: 115, vy: 0, when: { deviceId: 'lower-lock-valve', value: true } }
    ],
    required: [
      { deviceId: 'north-station-valve', value: true },
      { deviceId: 'north-deflector', value: 2 },
      { deviceId: 'hidden-sponge-receiver', value: true },
      { deviceId: 'lower-lock-valve', value: true },
      { deviceId: 'transit-relief-wheel', value: 1 }
    ]
  },
  15: {
    id: 'aurora-vault', title: 'Wake the Aurora Vault',
    sequence: ['low-beacon', 'vault-beacon', 'crown-beacon'],
    sonarRange: 900,
    devices: [
      device('low-beacon', 'activate', 760, 335, 'Low aurora beacon'),
      device('vault-beacon', 'activate', 2240, 335, 'Vault aurora beacon', {
        requiresDevices: [{ deviceId: 'low-beacon', value: true }],
        blockedHint: 'Activate the low aurora beacon before the vault beacon.'
      }),
      device('hidden-archive-receiver', 'activate', 4250, 330, 'Hidden archive receiver', {
        hidden: true, requiresDevices: [{ deviceId: 'aurora-prism', value: true }],
        blockedHint: 'Focus the prism wheel and light the aurora prism before activating the archive receiver.'
      }),
      device('crown-beacon', 'activate', 3730, 335, 'Crown aurora beacon', {
        requiresDevices: [{ deviceId: 'vault-beacon', value: true }],
        blockedHint: 'Activate the vault aurora beacon before the crown beacon.'
      }),
      device('prism-wheel', 'rotate', 4050, 330, 'Align the prism wheel', {
        target: 2, requiresSequence: true,
        requiresDevices: [{ deviceId: 'crown-beacon', value: true }],
        blockedHint: 'Restore all three aurora beacons before turning the prism wheel.'
      }),
      device('aurora-prism', 'receiver', 4600, 330, 'Aurora vault prism', { external: true })
    ],
    lightNetwork: {
      sources: [{ id: 'vault-lantern', x: 3400, y: 205, direction: { x: 650, y: 125 }, maxDistance: 1500 }],
      mirrors: [{ deviceId: 'prism-wheel', x: 4050, y: 330, radius: 26, normals: beamNormals(2, { x: -0.095, y: 0.995 }) }],
      receivers: [{ id: 'aurora-prism', x: 4600, y: 330, radius: 28 }]
    },
    required: [
      { deviceId: 'low-beacon', value: true },
      { deviceId: 'vault-beacon', value: true },
      { deviceId: 'hidden-archive-receiver', value: true },
      { deviceId: 'crown-beacon', value: true },
      { deviceId: 'prism-wheel', value: 2 },
      { deviceId: 'aurora-prism', value: true }
    ],
    bossWeakness: { label: 'Ice Leviathan heart', windowMs: 1900 }
  },
  17: {
    id: 'black-smoker-fields', title: 'Stabilize the Three Smoker Vents', sonarRange: 850,
    phases: [{
      id: 'smoker-pulse', periodMs: 4200, activeMs: 1800, offsetMs: 0,
      label: 'SMOKER PULSE', activeLabel: 'SURGE', restLabel: 'QUIET',
      x: 2650, y: 238
    }],
    devices: [
      device('hidden-smoker-receiver', 'activate', 760, 335, 'Hidden smoker receiver', { hidden: true }),
      device('west-basalt-baffle', 'rotate', 1500, 335, 'Turn the western basalt baffle', {
        target: 2, requiresDevices: [{ deviceId: 'hidden-smoker-receiver', value: true }],
        blockedHint: 'Use sonar to find and wake the hidden smoker receiver before turning the western baffle.'
      }),
      device('smoker-core', 'move', 2500, 345, 'Guide the basalt core through the pulse lane', {
        positions: 2, target: 1, pushable: true, w: 56, h: 46,
        bounds: { minX: 2440, maxX: 2840, minY: 295, maxY: 425 },
        stops: [{ x: 2500, y: 345 }, { x: 2840, y: 345 }],
        requiresDevices: [{ deviceId: 'west-basalt-baffle', value: 2 }],
        blockedHint: 'Align the western basalt baffle before guiding the core through the pulse lane.'
      }),
      device('smoker-cradle', 'plate', 2840, 345, 'Basalt smoker cradle', { w: 108, h: 52, linkedObject: 'smoker-core' }),
      device('east-basalt-baffle', 'rotate', 3600, 335, 'Turn the eastern basalt baffle', {
        target: 3, requiresDevices: [{ deviceId: 'smoker-cradle', value: true }],
        blockedHint: 'Seat the basalt core in its cradle before turning the eastern baffle.'
      }),
      device('smoker-regulator', 'activate', 4250, 330, 'Stabilize the smoker regulator', {
        requiresDevices: [{ deviceId: 'east-basalt-baffle', value: 3 }],
        blockedHint: 'Align the eastern basalt baffle before stabilizing the regulator.'
      })
    ],
    currents: [
      { x: 1320, y: 280, w: 560, h: 180, vx: 95, vy: -8, when: { deviceId: 'west-basalt-baffle', value: 2 } },
      { x: 2440, y: 280, w: 440, h: 180, vx: 105, vy: 0, when: { phaseId: 'smoker-pulse', active: true } },
      { x: 3340, y: 280, w: 560, h: 180, vx: 90, vy: 8, when: { deviceId: 'east-basalt-baffle', value: 3 } }
    ],
    required: [
      { deviceId: 'hidden-smoker-receiver', value: true },
      { deviceId: 'west-basalt-baffle', value: 2 },
      { deviceId: 'smoker-core', value: 1 },
      { deviceId: 'smoker-cradle', value: true },
      { deviceId: 'east-basalt-baffle', value: 3 },
      { deviceId: 'smoker-regulator', value: true }
    ]
  },
  18: {
    id: 'abyssal-engine', title: 'Restart the Abyssal Engine', sonarRange: 900,
    devices: [
      device('intake-valve', 'toggle', 700, 340, 'Open the engine intake valve'),
      device('intake-deflector', 'rotate', 1450, 335, 'Align the intake deflector', {
        target: 2, requiresDevices: [{ deviceId: 'intake-valve', value: true }],
        blockedHint: 'Open the engine intake valve before turning the intake deflector.'
      }),
      device('hidden-echo-receiver', 'activate', 2300, 330, 'Wake the hidden echo coil', {
        hidden: true, requiresDevices: [{ deviceId: 'intake-prism', value: true }],
        blockedHint: 'Align the intake deflector until the intake prism lights before waking the echo coil.'
      }),
      device('pressure-coil', 'toggle', 3000, 340, 'Open the pressure coil', {
        requiresDevices: [{ deviceId: 'hidden-echo-receiver', value: true }],
        blockedHint: 'Use sonar to locate and wake the hidden echo coil before opening the pressure coil.'
      }),
      device('light-coil', 'rotate', 3600, 335, 'Focus the engine light coil', {
        target: 3, requiresDevices: [{ deviceId: 'pressure-coil', value: true }],
        blockedHint: 'Open the pressure coil before focusing the engine light coil.'
      }),
      device('intake-prism', 'receiver', 1900, 335, 'Intake prism', { external: true }),
      device('engine-prism', 'receiver', 4400, 335, 'Engine prism', { external: true }),
      device('engine-heart', 'activate', 4250, 330, 'Restart the abyssal engine heart', {
        requiresDevices: [
          { deviceId: 'light-coil', value: 3 },
          { deviceId: 'engine-prism', value: true }
        ],
        blockedHint: 'Focus the light coil until the engine prism is illuminated.'
      })
    ],
    lightNetwork: {
      sources: [
        { id: 'intake-lantern', x: 700, y: 205, direction: { x: 750, y: 130 }, maxDistance: 1800 },
        { id: 'engine-lantern', x: 3000, y: 205, direction: { x: 600, y: 130 }, maxDistance: 1800 }
      ],
      mirrors: [
        { deviceId: 'intake-deflector', x: 1450, y: 335, radius: 26, normals: beamNormals(2, { x: -0.086, y: 0.996 }) },
        { deviceId: 'light-coil', x: 3600, y: 335, radius: 26, normals: beamNormals(3, { x: -0.113, y: 0.994 }) }
      ],
      receivers: [
        { id: 'intake-prism', x: 1900, y: 335, radius: 28 },
        { id: 'engine-prism', x: 4400, y: 335, radius: 28 }
      ]
    },
    currents: [
      { x: 820, y: 280, w: 820, h: 180, vx: 115, vy: 0, when: { deviceId: 'intake-deflector', value: 2 } },
      { x: 2200, y: 280, w: 850, h: 180, vx: 0, vy: -115, when: { deviceId: 'pressure-coil', value: true } },
      { x: 3200, y: 280, w: 850, h: 180, vx: 120, vy: 0, when: { deviceId: 'light-coil', value: 3 } }
    ],
    required: [
      { deviceId: 'intake-valve', value: true },
      { deviceId: 'intake-deflector', value: 2 },
      { deviceId: 'hidden-echo-receiver', value: true },
      { deviceId: 'pressure-coil', value: true },
      { deviceId: 'light-coil', value: 3 },
      { deviceId: 'intake-prism', value: true },
      { deviceId: 'engine-prism', value: true },
      { deviceId: 'engine-heart', value: true }
    ],
    bossWeakness: { label: 'Hadal Sovereign core', windowMs: 1700 }
  },
  19: {
    id: 'rune-fjords', title: 'Restore the Three Fjord Runes', sonarRange: 900,
    sequence: ['shore-rune', 'tide-rune', 'sky-rune'],
    devices: [
      device('shore-rune', 'activate', 700, 335, 'Shore rune'),
      device('tide-rune', 'activate', 2150, 335, 'Tide rune', {
        requiresDevices: [{ deviceId: 'shore-rune', value: true }],
        blockedHint: 'Restore the shore rune before activating the tide rune.'
      }),
      device('sky-rune', 'activate', 3650, 335, 'Hidden sky rune', {
        hidden: true, requiresDevices: [{ deviceId: 'tide-rune', value: true }],
        blockedHint: 'Restore the tide rune before activating the hidden sky rune.'
      }),
      device('fjord-gate', 'rotate', 4250, 330, 'Align the fjord gate', {
        target: 1, requiresSequence: true,
        requiresDevices: [{ deviceId: 'sky-rune', value: true }],
        blockedHint: 'Restore all three fjord runes before aligning the gate.'
      }),
      device('fjord-prism', 'receiver', 4650, 330, 'Fjord prism', { external: true })
    ],
    lightNetwork: {
      sources: [{ id: 'fjord-lantern', x: 3650, y: 205, direction: { x: 600, y: 125 }, maxDistance: 1300 }],
      mirrors: [{ deviceId: 'fjord-gate', x: 4250, y: 330, radius: 26, normals: beamNormals(1, { x: -0.103, y: 0.995 }) }],
      receivers: [{ id: 'fjord-prism', x: 4650, y: 330, radius: 28 }]
    },
    currents: [{ x: 2600, y: 280, w: 700, h: 180, vx: 105, vy: 0, when: { deviceId: 'tide-rune', value: true } }],
    required: [
      { deviceId: 'shore-rune', value: true },
      { deviceId: 'tide-rune', value: true },
      { deviceId: 'sky-rune', value: true },
      { deviceId: 'fjord-gate', value: 1 },
      { deviceId: 'fjord-prism', value: true }
    ]
  },
  20: {
    id: 'roots-of-yggdrasil', title: 'Reconnect the World Roots', sonarRange: 900,
    sequence: ['hidden-root-rune-a', 'hidden-root-rune-b'],
    devices: [
      device('west-root-weight', 'move', 850, 345, 'Seat the western root weight', {
        positions: 2, target: 1, pushable: true, w: 52, h: 42,
        bounds: { minX: 790, maxX: 1200, minY: 300, maxY: 420 },
        stops: [{ x: 850, y: 345 }, { x: 1200, y: 345 }]
      }),
      device('west-root-plate', 'plate', 1200, 345, 'Western root cradle', { w: 104, h: 50, linkedObject: 'west-root-weight' }),
      device('root-current-valve', 'toggle', 2200, 340, 'Open the World Tree current'),
      device('hidden-root-rune-a', 'activate', 2300, 330, 'First hidden root rune', {
        hidden: true, requiresDevices: [{ deviceId: 'root-current-valve', value: true }],
        blockedHint: 'Open the World Tree current before searching for its root runes.'
      }),
      device('hidden-root-rune-b', 'activate', 2650, 330, 'Second hidden root rune', {
        hidden: true, requiresDevices: [{ deviceId: 'hidden-root-rune-a', value: true }],
        blockedHint: 'Activate the first hidden root rune before the second.'
      }),
      device('east-root-weight', 'move', 3300, 345, 'Seat the eastern root weight', {
        positions: 2, target: 1, pushable: true, w: 52, h: 42,
        requiresDevices: [{ deviceId: 'hidden-root-rune-b', value: true }],
        blockedHint: 'Restore both hidden root runes before moving the eastern root weight.',
        bounds: { minX: 3240, maxX: 3600, minY: 300, maxY: 420 },
        stops: [{ x: 3300, y: 345 }, { x: 3600, y: 345 }]
      }),
      device('east-root-plate', 'plate', 3600, 345, 'Eastern root cradle', { w: 104, h: 50, linkedObject: 'east-root-weight' }),
      device('world-tree-mirror', 'rotate', 4150, 335, 'Focus the World Tree mirror', {
        target: 2, requiresDevices: [
          { deviceId: 'west-root-plate', value: true },
          { deviceId: 'east-root-plate', value: true }
        ],
        blockedHint: 'Seat both root weights in their cradles before focusing the World Tree mirror.'
      }),
      device('world-root-prism', 'receiver', 4600, 335, 'World root prism', { external: true })
    ],
    lightNetwork: {
      sources: [{ id: 'world-tree-lantern', x: 2650, y: 205, direction: { x: 1500, y: 130 }, maxDistance: 2200 }],
      mirrors: [{ deviceId: 'world-tree-mirror', x: 4150, y: 335, radius: 26, normals: beamNormals(2, { x: -0.043, y: 0.999 }) }],
      receivers: [{ id: 'world-root-prism', x: 4600, y: 335, radius: 28 }]
    },
    currents: [
      { x: 760, y: 280, w: 500, h: 180, vx: 105, vy: 0, when: { deviceId: 'root-current-valve', value: true } },
      { x: 3160, y: 280, w: 500, h: 180, vx: 105, vy: 0, when: { deviceId: 'root-current-valve', value: true } }
    ],
    required: [
      { deviceId: 'west-root-weight', value: 1 },
      { deviceId: 'west-root-plate', value: true },
      { deviceId: 'root-current-valve', value: true },
      { deviceId: 'hidden-root-rune-a', value: true },
      { deviceId: 'hidden-root-rune-b', value: true },
      { deviceId: 'east-root-weight', value: 1 },
      { deviceId: 'east-root-plate', value: true },
      { deviceId: 'world-tree-mirror', value: 2 },
      { deviceId: 'world-root-prism', value: true }
    ]
  },
  21: {
    id: 'ragnarok-sanctum', title: 'Unseal the Ragnarok Sanctum', sonarRange: 900,
    sequence: ['fjord-rune-a', 'fjord-rune-b', 'fjord-rune-c'],
    devices: [
      device('fjord-rune-a', 'activate', 700, 335, 'First fjord rune'),
      device('fjord-rune-b', 'activate', 1500, 335, 'Second fjord rune', {
        requiresDevices: [{ deviceId: 'fjord-rune-a', value: true }],
        blockedHint: 'Activate the first fjord rune before the second.'
      }),
      device('fjord-rune-c', 'activate', 2500, 335, 'Hidden sky rune', {
        hidden: true, requiresDevices: [{ deviceId: 'fjord-rune-b', value: true }],
        blockedHint: 'Activate the second fjord rune before the hidden sky rune.'
      }),
      device('root-valve', 'toggle', 2850, 340, 'Open the World Root current', {
        requiresSequence: true, requiresDevices: [{ deviceId: 'fjord-rune-c', value: true }],
        blockedHint: 'Restore all three fjord runes before opening the World Root current.'
      }),
      device('root-anchor', 'move', 3000, 345, 'Seat the final root anchor', {
        positions: 2, target: 1, pushable: true, w: 56, h: 46,
        requiresDevices: [{ deviceId: 'root-valve', value: true }],
        blockedHint: 'Open the World Root current before moving the final root anchor.',
        bounds: { minX: 2940, maxX: 3400, minY: 295, maxY: 425 },
        stops: [{ x: 3000, y: 345 }, { x: 3400, y: 345 }]
      }),
      device('root-cradle', 'plate', 3400, 345, 'Sanctum root cradle', { w: 108, h: 52, linkedObject: 'root-anchor' }),
      device('hidden-aurora-receiver', 'activate', 3650, 330, 'Hidden aurora seal', {
        hidden: true, requiresDevices: [
          { deviceId: 'root-cradle', value: true },
          { deviceId: 'sanctum-prism', value: true }
        ],
        blockedHint: 'Seat the root anchor, then align the sanctum wheel and illuminate its prism.'
      }),
      device('sanctum-wheel', 'rotate', 4250, 330, 'Align the Ragnarok wheel', {
        target: 2, requiresDevices: [{ deviceId: 'root-cradle', value: true }],
        blockedHint: 'Seat the final root anchor in its cradle before aligning the Ragnarok wheel.'
      }),
      device('sanctum-prism', 'receiver', 4650, 330, 'Sanctum prism', { external: true })
    ],
    lightNetwork: {
      sources: [{ id: 'sanctum-lantern', x: 2500, y: 205, direction: { x: 1750, y: 125 }, maxDistance: 2300 }],
      mirrors: [{ deviceId: 'sanctum-wheel', x: 4250, y: 330, radius: 26, normals: beamNormals(2, { x: -0.036, y: 0.999 }) }],
      receivers: [{ id: 'sanctum-prism', x: 4650, y: 330, radius: 28 }]
    },
    currents: [{ x: 2940, y: 280, w: 500, h: 180, vx: 105, vy: 0, when: { deviceId: 'root-valve', value: true } }],
    required: [
      { deviceId: 'fjord-rune-a', value: true },
      { deviceId: 'fjord-rune-b', value: true },
      { deviceId: 'fjord-rune-c', value: true },
      { deviceId: 'root-valve', value: true },
      { deviceId: 'root-anchor', value: 1 },
      { deviceId: 'root-cradle', value: true },
      { deviceId: 'hidden-aurora-receiver', value: true },
      { deviceId: 'sanctum-wheel', value: 2 },
      { deviceId: 'sanctum-prism', value: true }
    ],
    bossWeakness: { label: 'Frost Jotunn rune heart', windowMs: 1600 }
  }

});

/** Bespoke Echo Trials: each alternate guardian has its own puzzle instead of replaying its campaign level. */
export const BONUS_PUZZLE_LEVELS = Object.freeze({
  1: {
    id: 'echo-tidal-chorus', bonusIndex: 1, title: 'Restore the Tidal Chorus', sonarRange: 820,
    sequence: ['echo-pearl-a', 'echo-pearl-b', 'echo-pearl-c'],
    schools: [{
      id: 'tidal-chorus-school', x: 360, y: 280, speed: 165,
      route: [{ x: 650, y: 345 }, { x: 1650, y: 330 }, { x: 2920, y: 345 }, { x: 3550, y: 330 }, { x: 4100, y: 330 }],
      routeDevices: ['echo-pearl-a', 'echo-pearl-b', 'echo-pearl-c', 'tidal-vane', 'coral-crown-mirror']
    }],
    devices: [
      device('echo-pearl-a', 'activate', 650, 345, 'First chorus pearl'),
      device('echo-pearl-b', 'activate', 1650, 330, 'Second chorus pearl', { requiresDevices: [{ deviceId: 'echo-pearl-a', value: true }], blockedHint: 'Awaken the first chorus pearl before the second.' }),
      device('echo-pearl-c', 'activate', 2920, 345, 'Third chorus pearl', { requiresDevices: [{ deviceId: 'echo-pearl-b', value: true }], blockedHint: 'Awaken the second chorus pearl before the third.' }),
      device('tidal-vane', 'rotate', 3550, 330, 'Turn the tidal vane', { target: 1, requiresSequence: true, requiresDevices: [{ deviceId: 'echo-pearl-c', value: true }], blockedHint: 'Restore all three chorus pearls before turning the tidal vane.' }),
      device('coral-crown-mirror', 'rotate', 4100, 330, 'Focus the coral crown mirror', { target: 2, requiresDevices: [{ deviceId: 'tidal-vane', value: 1 }], blockedHint: 'Turn the tidal vane to feed the crown mirror.' }),
      device('coral-echo-prism', 'receiver', 4620, 330, 'Coral echo prism', { external: true })
    ],
    lightNetwork: {
      sources: [{ id: 'tidal-lantern', x: 3450, y: 205, direction: { x: 650, y: 125 }, maxDistance: 1700 }],
      mirrors: [{ deviceId: 'coral-crown-mirror', x: 4100, y: 330, radius: 26, normals: beamNormals(2, { x: -0.092, y: 0.996 }) }],
      receivers: [{ id: 'coral-echo-prism', x: 4620, y: 330, radius: 28 }]
    },
    currents: [{ x: 2940, y: 280, w: 610, h: 180, vx: 105, vy: -10, when: { deviceId: 'tidal-vane', value: 1 } }],
    required: [
      { deviceId: 'echo-pearl-a', value: true }, { deviceId: 'echo-pearl-b', value: true },
      { deviceId: 'echo-pearl-c', value: true }, { deviceId: 'tidal-vane', value: 1 },
      { deviceId: 'coral-crown-mirror', value: 2 }, { deviceId: 'coral-echo-prism', value: true }
    ],
    bossWeakness: { label: 'Ascendant Warden heart', windowMs: 1800 }
  },
  2: {
    id: 'echo-colossus-foundry', bonusIndex: 2, title: 'Rebalance the Echo Foundry',
    devices: [
      device('foundry-west-weight', 'move', 700, 345, 'Seat the western foundry weight', { positions: 2, target: 1, pushable: true, w: 56, h: 44, bounds: { minX: 650, maxX: 1080, minY: 300, maxY: 420 }, stops: [{ x: 700, y: 345 }, { x: 1080, y: 345 }] }),
      device('foundry-west-cradle', 'plate', 1080, 345, 'Western foundry cradle', { w: 108, h: 52, linkedObject: 'foundry-west-weight' }),
      device('resonance-switch', 'toggle', 1600, 340, 'Open the resonance bridge', { requiresDevices: [{ deviceId: 'foundry-west-cradle', value: true }], blockedHint: 'Seat the western weight before opening the resonance bridge.' }),
      device('foundry-east-weight', 'move', 2700, 345, 'Push the eastern foundry weight', { positions: 2, target: 1, pushable: true, w: 56, h: 44, bounds: { minX: 2640, maxX: 3100, minY: 300, maxY: 420 }, stops: [{ x: 2700, y: 345 }, { x: 3100, y: 345 }], requiresDevices: [{ deviceId: 'resonance-switch', value: true }], blockedHint: 'Open the resonance bridge before moving the eastern weight.' }),
      device('foundry-east-cradle', 'plate', 3100, 345, 'Eastern foundry cradle', { w: 108, h: 52, linkedObject: 'foundry-east-weight' }),
      device('colossus-drum', 'activate', 3650, 330, 'Strike the colossus drum', { requiresDevices: [{ deviceId: 'foundry-east-cradle', value: true }], blockedHint: 'Seat the eastern weight to charge the colossus drum.' }),
      device('foundry-seal-mirror', 'rotate', 4100, 330, 'Turn the foundry seal mirror', { target: 2, requiresDevices: [{ deviceId: 'colossus-drum', value: true }], blockedHint: 'Strike the colossus drum before aligning the seal mirror.' }),
      device('foundry-seal-prism', 'receiver', 4620, 330, 'Foundry seal prism', { external: true })
    ],
    lightNetwork: {
      sources: [{ id: 'foundry-lantern', x: 3400, y: 205, direction: { x: 700, y: 125 }, maxDistance: 1650 }],
      mirrors: [{ deviceId: 'foundry-seal-mirror', x: 4100, y: 330, radius: 26, normals: beamNormals(2, { x: -0.092, y: 0.996 }) }],
      receivers: [{ id: 'foundry-seal-prism', x: 4620, y: 330, radius: 28 }]
    },
    currents: [
      { x: 1120, y: 280, w: 420, h: 180, vx: 95, vy: 0, when: { deviceId: 'resonance-switch', value: true } },
      { x: 3160, y: 280, w: 420, h: 180, vx: 100, vy: -6, when: { deviceId: 'colossus-drum', value: true } }
    ],
    required: [
      { deviceId: 'foundry-west-weight', value: 1 }, { deviceId: 'foundry-west-cradle', value: true },
      { deviceId: 'resonance-switch', value: true }, { deviceId: 'foundry-east-weight', value: 1 },
      { deviceId: 'foundry-east-cradle', value: true }, { deviceId: 'colossus-drum', value: true },
      { deviceId: 'foundry-seal-mirror', value: 2 }, { deviceId: 'foundry-seal-prism', value: true }
    ],
    bossWeakness: { label: 'Echo Colossus core', windowMs: 1700 }
  },
  3: {
    id: 'echo-void-hunt', bonusIndex: 3, title: 'Track the Three Void Signatures', sonarRange: 920,
    sequence: ['void-signature-a', 'void-signature-b', 'void-signature-c'],
    phases: [{ id: 'void-tide', periodMs: 3600, activeMs: 1450, offsetMs: 0, label: 'VOID TIDE', activeLabel: 'PULL', restLabel: 'STILL', x: 2450, y: 235 }],
    devices: [
      device('void-signature-a', 'activate', 680, 330, 'First hidden void signature', { hidden: true }),
      device('void-signature-b', 'activate', 2220, 330, 'Second hidden void signature', { hidden: true, requiresDevices: [{ deviceId: 'void-signature-a', value: true }], blockedHint: 'Find and activate the first void signature before the second.' }),
      device('void-signature-c', 'activate', 3650, 330, 'Final hidden void signature', { hidden: true, requiresDevices: [{ deviceId: 'void-signature-b', value: true }], blockedHint: 'Find and activate the second void signature before the final one.' }),
      device('void-heart-anchor', 'activate', 4310, 330, 'Bind the void heart', { requiresSequence: true, requiresDevices: [{ deviceId: 'void-signature-c', value: true }], blockedHint: 'Track all three signatures in order before binding the void heart.' })
    ],
    currents: [
      { x: 900, y: 280, w: 760, h: 180, vx: 115, vy: -12, when: { phaseId: 'void-tide', active: true } },
      { x: 2600, y: 280, w: 760, h: 180, vx: -100, vy: 10, when: { phaseId: 'void-tide', active: false } }
    ],
    required: [
      { deviceId: 'void-signature-a', value: true }, { deviceId: 'void-signature-b', value: true },
      { deviceId: 'void-signature-c', value: true }, { deviceId: 'void-heart-anchor', value: true }
    ],
    bossWeakness: { label: 'Void Emperor core', windowMs: 1500 }
  },
  4: {
    id: 'echo-thorn-circuit', bonusIndex: 4, title: 'Carry the Thornheart Seed',
    sequence: ['thorn-bloom-a', 'thorn-bloom-b', 'thorn-bloom-c'],
    schools: [{
      id: 'thornheart-glowfish', x: 300, y: 270, speed: 155,
      route: [{ x: 620, y: 340 }, { x: 1680, y: 335 }, { x: 2820, y: 335 }, { x: 3340, y: 330 }, { x: 3900, y: 345 }],
      routeDevices: ['thorn-bloom-a', 'thorn-bloom-b', 'thorn-bloom-c', 'thornheart-fan', 'thornheart-seed']
    }],
    devices: [
      device('thorn-bloom-a', 'activate', 620, 340, 'First thorn bloom'),
      device('thorn-bloom-b', 'activate', 1680, 335, 'Second thorn bloom', { requiresDevices: [{ deviceId: 'thorn-bloom-a', value: true }], blockedHint: 'Awaken the first thorn bloom before the second.' }),
      device('thorn-bloom-c', 'activate', 2820, 335, 'Third thorn bloom', { requiresDevices: [{ deviceId: 'thorn-bloom-b', value: true }], blockedHint: 'Awaken the second thorn bloom before the third.' }),
      device('thornheart-fan', 'rotate', 3340, 330, 'Aim the thornheart fan', { target: 2, requiresSequence: true, requiresDevices: [{ deviceId: 'thorn-bloom-c', value: true }], blockedHint: 'Restore the three thorn blooms before aiming the fan.' }),
      device('thornheart-seed', 'move', 3650, 345, 'Carry the thornheart seed to its cradle', { positions: 2, target: 1, pushable: true, w: 56, h: 44, bounds: { minX: 3600, maxX: 4100, minY: 300, maxY: 420 }, stops: [{ x: 3650, y: 345 }, { x: 4100, y: 345 }], requiresDevices: [{ deviceId: 'thornheart-fan', value: 2 }], blockedHint: 'Aim the thornheart fan before the seed can ride its current.' }),
      device('thornheart-cradle', 'plate', 4100, 345, 'Thornheart seed cradle', { w: 112, h: 54, linkedObject: 'thornheart-seed' }),
      device('thornheart-seal', 'activate', 4450, 330, 'Wake the thornheart seal', { requiresDevices: [{ deviceId: 'thornheart-cradle', value: true }], blockedHint: 'Carry the seed into its cradle to wake the thornheart seal.' })
    ],
    currents: [{ x: 3600, y: 280, w: 500, h: 180, vx: 145, vy: 0, when: { deviceId: 'thornheart-fan', value: 2 } }],
    required: [
      { deviceId: 'thorn-bloom-a', value: true }, { deviceId: 'thorn-bloom-b', value: true },
      { deviceId: 'thorn-bloom-c', value: true }, { deviceId: 'thornheart-fan', value: 2 },
      { deviceId: 'thornheart-seed', value: 1 }, { deviceId: 'thornheart-cradle', value: true },
      { deviceId: 'thornheart-seal', value: true }
    ],
    bossWeakness: { label: 'Thorn Guardian heart', windowMs: 1900 }
  },
  5: {
    id: 'echo-whiteout-prisms', bonusIndex: 5, title: 'Pierce the Whiteout', sonarRange: 900,
    devices: [
      device('whiteout-mirror-a', 'rotate', 700, 340, 'Shoreline ice mirror', { target: 1 }),
      device('whiteout-prism-a', 'receiver', 1450, 340, 'Shoreline prism', { external: true }),
      device('whiteout-mirror-b', 'rotate', 2130, 335, 'Glacier cavern mirror', { target: 3, requiresDevices: [{ deviceId: 'whiteout-prism-a', value: true }], blockedHint: 'Light the shoreline prism before turning the cavern mirror.' }),
      device('whiteout-prism-b', 'receiver', 2920, 335, 'Glacier cavern prism', { external: true }),
      device('hidden-whiteout-shard', 'activate', 3400, 330, 'Hidden whiteout shard', { hidden: true, requiresDevices: [{ deviceId: 'whiteout-prism-b', value: true }], blockedHint: 'Light the cavern prism before searching for the hidden shard.' }),
      device('whiteout-mirror-c', 'rotate', 3980, 335, 'Aurora crown mirror', { target: 2, requiresDevices: [{ deviceId: 'hidden-whiteout-shard', value: true }], blockedHint: 'Use sonar to uncover the whiteout shard before aligning the crown mirror.' }),
      device('whiteout-prism-c', 'receiver', 4500, 335, 'Aurora crown prism', { external: true })
    ],
    lightNetwork: {
      sources: [
        { id: 'whiteout-lantern-a', x: 180, y: 225, direction: { x: 520, y: 115 }, maxDistance: 1800 },
        { id: 'whiteout-lantern-b', x: 1500, y: 225, direction: { x: 630, y: 110 }, maxDistance: 1800 },
        { id: 'whiteout-lantern-c', x: 3000, y: 225, direction: { x: 980, y: 110 }, maxDistance: 1800 }
      ],
      mirrors: [
        { deviceId: 'whiteout-mirror-a', x: 700, y: 340, radius: 26, normals: beamNormals(1, { x: -0.107, y: 0.994 }) },
        { deviceId: 'whiteout-mirror-b', x: 2130, y: 335, radius: 26, normals: beamNormals(3, { x: -0.085, y: 0.996 }) },
        { deviceId: 'whiteout-mirror-c', x: 3980, y: 335, radius: 26, normals: beamNormals(2, { x: -0.056, y: 0.998 }) }
      ],
      receivers: [
        { id: 'whiteout-prism-a', x: 1450, y: 340, radius: 28 },
        { id: 'whiteout-prism-b', x: 2920, y: 335, radius: 28 },
        { id: 'whiteout-prism-c', x: 4500, y: 335, radius: 28 }
      ]
    },
    required: [
      { deviceId: 'whiteout-mirror-a', value: 1 }, { deviceId: 'whiteout-prism-a', value: true },
      { deviceId: 'whiteout-mirror-b', value: 3 }, { deviceId: 'whiteout-prism-b', value: true },
      { deviceId: 'hidden-whiteout-shard', value: true }, { deviceId: 'whiteout-mirror-c', value: 2 },
      { deviceId: 'whiteout-prism-c', value: true }
    ],
    bossWeakness: { label: 'Whiteout Leviathan heart', windowMs: 1600 }
  },
  6: {
    id: 'echo-pressure-cycle', bonusIndex: 6, title: 'Time the Pressure Cycle',
    phases: [{ id: 'deep-pressure-pulse', periodMs: 3600, activeMs: 1400, offsetMs: 0, label: 'PRESSURE PULSE', activeLabel: 'SURGE', restLabel: 'SETTLE', x: 2650, y: 235 }],
    devices: [
      device('deep-pressure-valve-a', 'toggle', 700, 340, 'Open the western pressure valve'),
      device('deep-pressure-valve-b', 'toggle', 1550, 340, 'Open the eastern pressure valve', { requiresDevices: [{ deviceId: 'deep-pressure-valve-a', value: true }], blockedHint: 'Open the western pressure valve before the eastern valve.' }),
      device('deep-pressure-core', 'move', 2500, 345, 'Ride the pressure surge with the core', { positions: 2, target: 1, pushable: true, w: 56, h: 46, bounds: { minX: 2440, maxX: 2800, minY: 295, maxY: 425 }, stops: [{ x: 2500, y: 345 }, { x: 2800, y: 345 }], requiresDevices: [{ deviceId: 'deep-pressure-valve-a', value: true }, { deviceId: 'deep-pressure-valve-b', value: true }], blockedHint: 'Open both pressure valves before the core can move.' }),
      device('deep-pressure-cradle', 'plate', 2800, 345, 'Deep pressure cradle', { w: 112, h: 54, linkedObject: 'deep-pressure-core' }),
      device('pressure-relief-wheel', 'rotate', 3600, 335, 'Set the pressure relief wheel', { target: 1, requiresDevices: [{ deviceId: 'deep-pressure-cradle', value: true }], blockedHint: 'Wait for a surge to seat the pressure core before setting the relief wheel.' }),
      device('deep-pressure-seal', 'activate', 4300, 330, 'Release the sovereign seal', { requiresDevices: [{ deviceId: 'pressure-relief-wheel', value: 1 }], blockedHint: 'Set the pressure relief wheel before releasing the seal.' })
    ],
    currents: [{ x: 2450, y: 280, w: 430, h: 180, vx: 160, vy: 0, when: { phaseId: 'deep-pressure-pulse', active: true } }],
    required: [
      { deviceId: 'deep-pressure-valve-a', value: true }, { deviceId: 'deep-pressure-valve-b', value: true },
      { deviceId: 'deep-pressure-core', value: 1 }, { deviceId: 'deep-pressure-cradle', value: true },
      { deviceId: 'pressure-relief-wheel', value: 1 }, { deviceId: 'deep-pressure-seal', value: true }
    ],
    bossWeakness: { label: 'Pressure Sovereign core', windowMs: 1450 }
  },
  7: {
    id: 'echo-ragnarok-seal', bonusIndex: 7, title: 'Seal the Last World Root', sonarRange: 900,
    sequence: ['echo-rune-a', 'echo-rune-b', 'echo-rune-c'],
    devices: [
      device('echo-rune-a', 'activate', 650, 335, 'First echo rune'),
      device('echo-rune-b', 'activate', 1600, 335, 'Second echo rune', { requiresDevices: [{ deviceId: 'echo-rune-a', value: true }], blockedHint: 'Restore the first echo rune before the second.' }),
      device('echo-rune-c', 'activate', 2550, 335, 'Hidden final echo rune', { hidden: true, requiresDevices: [{ deviceId: 'echo-rune-b', value: true }], blockedHint: 'Restore the second echo rune before revealing the final rune.' }),
      device('echo-root-valve', 'toggle', 2950, 340, 'Open the last world-root current', { requiresSequence: true, requiresDevices: [{ deviceId: 'echo-rune-c', value: true }], blockedHint: 'Restore the three echo runes before opening the world-root current.' }),
      device('echo-root-anchor', 'move', 3250, 345, 'Guide the root anchor into its cradle', { positions: 2, target: 1, pushable: true, w: 56, h: 46, bounds: { minX: 3190, maxX: 3650, minY: 295, maxY: 425 }, stops: [{ x: 3250, y: 345 }, { x: 3650, y: 345 }], requiresDevices: [{ deviceId: 'echo-root-valve', value: true }], blockedHint: 'Open the last world-root current before moving the anchor.' }),
      device('echo-root-cradle', 'plate', 3650, 345, 'Last world-root cradle', { w: 112, h: 54, linkedObject: 'echo-root-anchor' }),
      device('ragnarok-echo-mirror', 'rotate', 4200, 330, 'Align the Ragnarok echo mirror', { target: 2, requiresDevices: [{ deviceId: 'echo-root-cradle', value: true }], blockedHint: 'Seat the world-root anchor before aligning the echo mirror.' }),
      device('ragnarok-echo-prism', 'receiver', 4650, 330, 'Ragnarok echo prism', { external: true }),
      device('hidden-aurora-seal', 'activate', 3900, 330, 'Wake the hidden aurora seal', { hidden: true, requiresDevices: [{ deviceId: 'echo-root-cradle', value: true }, { deviceId: 'ragnarok-echo-prism', value: true }], blockedHint: 'Seat the root anchor and light the Ragnarok echo prism before waking the seal.' })
    ],
    lightNetwork: {
      sources: [{ id: 'ragnarok-echo-lantern', x: 3650, y: 205, direction: { x: 550, y: 125 }, maxDistance: 1600 }],
      mirrors: [{ deviceId: 'ragnarok-echo-mirror', x: 4200, y: 330, radius: 26, normals: beamNormals(2, { x: -0.092, y: 0.996 }) }],
      receivers: [{ id: 'ragnarok-echo-prism', x: 4650, y: 330, radius: 28 }]
    },
    currents: [{ x: 3190, y: 280, w: 460, h: 180, vx: 115, vy: 0, when: { deviceId: 'echo-root-valve', value: true } }],
    required: [
      { deviceId: 'echo-rune-a', value: true }, { deviceId: 'echo-rune-b', value: true },
      { deviceId: 'echo-rune-c', value: true }, { deviceId: 'echo-root-valve', value: true },
      { deviceId: 'echo-root-anchor', value: 1 }, { deviceId: 'echo-root-cradle', value: true },
      { deviceId: 'ragnarok-echo-mirror', value: 2 }, { deviceId: 'ragnarok-echo-prism', value: true },
      { deviceId: 'hidden-aurora-seal', value: true }
    ],
    bossWeakness: { label: 'Ragnarok Jotunn heart', windowMs: 1250 }
  }
});

export const FINAL_CONVERGENCE_PUZZLE = Object.freeze({
  id: 'final-convergence-heart', title: 'Harmonize the Seven Realm Fragments',
  sequence: ['convergence-shard-a', 'convergence-shard-b', 'convergence-shard-c', 'convergence-shard-d'],
  devices: [
    device('convergence-shard-a', 'activate', 620, 340, 'First realm fragment'),
    device('convergence-shard-b', 'activate', 1600, 335, 'Second realm fragment', { requiresDevices: [{ deviceId: 'convergence-shard-a', value: true }], blockedHint: 'Awaken the first realm fragment before the second.' }),
    device('convergence-shard-c', 'activate', 2700, 335, 'Third realm fragment', { requiresDevices: [{ deviceId: 'convergence-shard-b', value: true }], blockedHint: 'Awaken the second realm fragment before the third.' }),
    device('convergence-shard-d', 'activate', 3650, 335, 'Final realm fragment', { requiresDevices: [{ deviceId: 'convergence-shard-c', value: true }], blockedHint: 'Awaken the third realm fragment before the final one.' }),
    device('convergence-west-mirror', 'rotate', 1050, 330, 'Focus the western convergence mirror', { target: 1, requiresSequence: true, requiresDevices: [{ deviceId: 'convergence-shard-b', value: true }], blockedHint: 'Restore the first two realm fragments before focusing the western mirror.' }),
    device('convergence-west-prism', 'receiver', 1500, 330, 'Western convergence prism', { external: true }),
    device('convergence-east-mirror', 'rotate', 3450, 330, 'Focus the eastern convergence mirror', { target: 2, requiresSequence: true, requiresDevices: [{ deviceId: 'convergence-shard-d', value: true }, { deviceId: 'convergence-west-prism', value: true }], blockedHint: 'Restore all four fragments and light the western prism before focusing the eastern mirror.' }),
    device('convergence-east-prism', 'receiver', 4600, 330, 'Eastern convergence prism', { external: true }),
    device('convergence-heart', 'activate', 4200, 330, 'Awaken the heart of all realms', { requiresDevices: [{ deviceId: 'convergence-west-prism', value: true }, { deviceId: 'convergence-east-prism', value: true }], blockedHint: 'Light both convergence prisms before awakening the final heart.' })
  ],
  lightNetwork: {
    sources: [
      { id: 'convergence-west-lantern', x: 450, y: 205, direction: { x: 600, y: 125 }, maxDistance: 1500 },
      { id: 'convergence-east-lantern', x: 2750, y: 205, direction: { x: 700, y: 125 }, maxDistance: 1900 }
    ],
    mirrors: [
      { deviceId: 'convergence-west-mirror', x: 1050, y: 330, radius: 26, normals: beamNormals(1, { x: -0.096, y: 0.995 }) },
      { deviceId: 'convergence-east-mirror', x: 3450, y: 330, radius: 26, normals: beamNormals(2, { x: -0.092, y: 0.996 }) }
    ],
    receivers: [
      { id: 'convergence-west-prism', x: 1500, y: 330, radius: 28 },
      { id: 'convergence-east-prism', x: 4600, y: 330, radius: 28 }
    ]
  },
  required: [
    { deviceId: 'convergence-shard-a', value: true }, { deviceId: 'convergence-shard-b', value: true },
    { deviceId: 'convergence-shard-c', value: true }, { deviceId: 'convergence-shard-d', value: true },
    { deviceId: 'convergence-west-mirror', value: 1 }, { deviceId: 'convergence-west-prism', value: true },
    { deviceId: 'convergence-east-mirror', value: 2 }, { deviceId: 'convergence-east-prism', value: true },
    { deviceId: 'convergence-heart', value: true }
  ],
  bossWeakness: { label: 'Primordial convergence heart', windowMs: 1100 }
});
