// Stage data. Every room is a 10x10 grid: row = y (0 = north), column = x (0 = west).
// Legend:
//  .  floor            ,  floor variant (grass)   :  path / paving
//  #  wall             b  bush / boulder (low)    T  tree        |  pillar
//  S  statue           F  brazier (lit)           ~  water (deadly)
//  o  stepping stone   (space) bottomless pit     ^  spike trap (timed)
//  G  gate (needs KEY) C  chasm (needs ROPE)      A  seal door (needs AMULET)
//  X  stage exit       =  bridge (made by rope)
// Exits: n = y<0, s = y>9, w = x<0, e = x>9.

const STAGES = [
  {
    name: 'THE ASHEN PLAINS', music: 's1',
    story: ['THE SHRINE BURNS BEHIND YOU.', 'YOUR MASTER\'S LAST WORDS:', '"RECLAIM THE FIVE SCROLLS."', 'CROSS THE ASHEN PLAINS. SURVIVE.'],
    pal: { f1: 8, f2: 9, path: 12, wt: 12, wl: 11, wr: 15, bush: 9, bushT: 8, water: 6, waterHi: 14, accent: 7 },
    start: { room: 'a', x: 2.5, y: 4.5 },
    rooms: {
      a: { map: ['##########', '#....b...#', '#........#', '#..b.....#', '#.........', '#.........', '#.....b..#', '#........#', '#..b.....#', '##########'],
        exits: { e: 'b' }, items: [{ t: 'staff', x: 6.5, y: 2.5 }], enemies: [] , hint: 'PICK UP THE STAFF. SPACE TO STRIKE.' },
      b: { map: ['####..####', '#........#', '#.b....b.#', '#........#', '..........', '..........', '#...bb...#', '#........#', '#.b......#', '##########'],
        exits: { w: 'a', e: 'c', n: 'd' }, items: [{ t: 'apple', x: 2.5, y: 6.5 }], enemies: [{ t: 'bandit', x: 6.5, y: 7.5 }] },
      d: { map: ['##########', '#...SS...#', '#........#', '#.b....b.#', '#........#', '#..b..b..#', '#........#', '#.b....b.#', '#........#', '####..####'],
        exits: { s: 'b' }, items: [{ t: 'key', x: 4.5, y: 2.5 }, { t: 'apple', x: 1.5, y: 8.5 }],
        enemies: [{ t: 'bandit', x: 3.5, y: 3.5 }, { t: 'bandit', x: 6.5, y: 6.5 }] },
      c: { map: ['####~~~###', '#...~~~..#', '#...~~~..#', '#...~o~..#', '....~o~...', '....~o~...', '#...~o~..#', '#...~~~..#', '#...~~~..#', '####~~~###'],
        exits: { w: 'b', e: 'e' }, items: [{ t: 'shuriken', x: 8.5, y: 7.5 }], enemies: [{ t: 'bandit', x: 8.0, y: 2.5 }],
        hint: 'K / SHIFT TO JUMP THE STONES.' },
      e: { map: ['##########', '#.....#XX#', '#..b..#XX#', '#.....#GG#', '.........#', '.........#', '#..b.....#', '#........#', '#....b...#', '##########'],
        exits: { w: 'c' }, items: [], enemies: [{ t: 'guard', x: 5.5, y: 6.5 }, { t: 'bandit', x: 2.5, y: 7.5 }],
        hint: 'STAND BY THE GATE. E TO USE THE KEY.' }
    }
  },
  {
    name: 'THE WHISPERING FOREST', music: 's2',
    story: ['THE TREES REMEMBER BLOOD.', 'AN OLD WOODCUTTER\'S HUT', 'MAY HOLD A ROPE TO CROSS', 'THE RAVINE. THE FOREST WATCHES.'],
    pal: { f1: 5, f2: 5, path: 9, wt: 13, wl: 5, wr: 9, bush: 5, bushT: 13, water: 6, waterHi: 3, accent: 13 },
    start: { room: 'a', x: 1.5, y: 4.5 },
    rooms: {
      a: { map: ['TTTTTTTTTT', 'T...T....T', 'T........T', 'T..T...T.T', 'T.........', 'T.........', 'T.T...T..T', 'T........T', 'T...T....T', 'TTTTTTTTTT'],
        exits: { e: 'b' }, items: [{ t: 'apple', x: 7.5, y: 7.5 }], enemies: [{ t: 'bandit', x: 6.5, y: 5.5 }] },
      b: { map: ['TTTT..TTTT', 'T........T', 'T.T....T.T', 'T...bb...T', '..........', '..........', 'T..T..T..T', 'T........T', 'T.T....T.T', 'TTTTTTTTTT'],
        exits: { w: 'a', n: 'c', e: 'd' }, items: [], enemies: [{ t: 'guard', x: 6.5, y: 7.5 }] },
      c: { map: ['TTTTTTTTTT', 'T.#####..T', 'T.#...#..T', 'T.#...#..T', 'T.##.##..T', 'T........T', 'T.T....T.T', 'T........T', 'T...T....T', 'TTTT..TTTT'],
        exits: { s: 'b' }, items: [{ t: 'rope', x: 4.5, y: 2.5 }, { t: 'nunchaku', x: 7.5, y: 2.5 }],
        enemies: [{ t: 'guard', x: 5.5, y: 6.5 }, { t: 'bandit', x: 2.5, y: 7.5 }] },
      d: { map: ['TTTTTTTTTT', 'T~~~~~~~~T', 'T~~~~~~~~T', 'T~~~~~~~~T', '..~o~o~o..', '..~o~o~o..', 'T~~~~~~~~T', 'T~~~~~~~~T', 'T~~~~~~~~T', 'TTTTTTTTTT'],
        exits: { w: 'b', e: 'e' }, items: [{ t: 'shuriken', x: 5.5, y: 5.5 }], enemies: [] },
      e: { map: ['TTTTTTTTTT', 'T...CCC..T', 'T...CCC..T', 'T...CCC..T', '....CCC.XT', '....CCC.XT', 'T...CCC..T', 'T...CCC..T', 'T...CCC..T', 'TTTTTTTTTT'],
        exits: { w: 'd' }, items: [], enemies: [{ t: 'samurai', x: 7.5, y: 2.5 }, { t: 'bandit', x: 2.5, y: 6.5 }],
        hint: 'TOO FAR TO JUMP. USE A ROPE AT THE EDGE.' }
    }
  },
  {
    name: 'GARDEN OF THE MOON GATE', music: 's3',
    story: ['BEAUTY HIDES DEATH.', 'ARCHERS LINE THE MOONLIT WALLS.', 'BENEATH THESE GARDENS LIE', 'THE CATACOMBS. BRING LIGHT.'],
    pal: { f1: 5, f2: 5, path: 15, wt: 10, wl: 2, wr: 8, bush: 5, bushT: 13, water: 6, waterHi: 14, accent: 10 },
    start: { room: 'a', x: 1.5, y: 4.5 },
    rooms: {
      a: { map: ['##########', '#,,,,,,,,#', '#,b,,,,b,#', '#,,,::,,,#', '#:::::::::', '#:::::::::', '#,,,::,,,#', '#,b,,,,b,#', '#,,,,,,,,#', '##########'],
        exits: { e: 'b' }, items: [{ t: 'apple', x: 1.5, y: 8.5 }], enemies: [{ t: 'guard', x: 6.5, y: 2.5 }] },
      b: { map: ['####::####', '#bb,::,bb#', '#b,,::,,b#', '#,,,::,,,#', '::::::::::', '::::::::::', '#,,,::,,,#', '#b,,::,,b#', '#bb,::,bb#', '####::####'],
        exits: { n: 'c', s: 'f', w: 'a', e: 'd' }, items: [], enemies: [{ t: 'archer', x: 7.5, y: 2.5 }, { t: 'guard', x: 2.5, y: 6.5 }] },
      c: { map: ['##########', '#~~~~~~~~#', '#~~~,,~~~#', '#~~~,,~~~#', '#~~~~~~~~#', '#~~~oo~~~#', '#~~~~~~~~#', '#,,,,,,,,#', '#,b,::,b,#', '####::####'],
        exits: { s: 'b' }, items: [{ t: 'torch', x: 4.5, y: 2.5 }, { t: 'shuriken', x: 8.5, y: 7.5 }], enemies: [{ t: 'guard', x: 6.5, y: 7.5 }] },
      f: { map: ['####::####', '#,,,::,,,#', '#,b,,,,b,#', '#,,,SS,,,#', '#,,,,,,,,#', '#,|,,,,|,#', '#,,,,,,,,#', '#,b,,,,b,#', '#,,,,,,,,#', '##########'],
        exits: { n: 'b' }, items: [{ t: 'key', x: 4.5, y: 4.5 }, { t: 'apple', x: 1.5, y: 8.5 }],
        enemies: [{ t: 'samurai', x: 4.5, y: 6.5 }, { t: 'archer', x: 7.5, y: 1.5 }] },
      d: { map: ['##########', '#,,,,,,,,#', '#,b,,,,b,#', '#,,,,,,,,#', ':::::::::G', ':::::::::G', '#,,,,,,,,#', '#,b,,,,b,#', '#,,,,,,,,#', '##########'],
        exits: { w: 'b', e: 'e' }, items: [], enemies: [{ t: 'guard', x: 5.5, y: 2.5 }, { t: 'guard', x: 5.5, y: 7.5 }] },
      e: { map: ['##########', '#,,,,,,,,#', '#,b,::,b,#', '#,,,::,,,#', ':::::::XX#', ':::::::XX#', '#,,,::,,,#', '#,b,::,b,#', '#,,,,,,,,#', '##########'],
        exits: { w: 'd' }, items: [], enemies: [{ t: 'samurai', x: 5.5, y: 3.5 }, { t: 'archer', x: 3.5, y: 7.5 }] }
    }
  },
  {
    name: 'THE CATACOMBS', music: 's4',
    story: ['THE DEAD DO NOT REST HERE.', 'BONES WALK THE DARKNESS.', 'TRAPS GUARD EVERY TURN.', 'FIND THE KEY. ESCAPE THE TOMB.'],
    pal: { f1: 11, f2: 12, path: 12, wt: 12, wl: 11, wr: 15, bush: 11, bushT: 12, water: 6, waterHi: 14, accent: 7 },
    start: { room: 'a', x: 1.5, y: 4.5 },
    rooms: {
      a: { map: ['##########', '#........#', '#.|....|.#', '#........#', '#.........', '#.........', '#.|....|.#', '#........#', '#........#', '##########'],
        exits: { e: 'b' }, items: [{ t: 'apple', x: 1.5, y: 1.5 }], enemies: [{ t: 'skeleton', x: 6.5, y: 7.5 }] },
      b: { map: ['##########', '#        #', '#        #', '#..^..^..#', '...^..^...', '...^..^...', '#..^..^..#', '#        #', '#        #', '##########'],
        exits: { w: 'a', e: 'c' }, dark: true, items: [], enemies: [{ t: 'skeleton', x: 4.5, y: 4.5 }],
        hint: 'SPIKES RISE AND FALL. TIME YOUR STEPS.' },
      c: { map: ['####..####', '#  #..#  #', '#  ....  #', '#........#', '....  ....', '....  ....', '#........#', '#^^....^^#', '#........#', '##########'],
        exits: { w: 'b', n: 'd', e: 'e' }, dark: true, items: [{ t: 'shuriken', x: 1.5, y: 8.5 }],
        enemies: [{ t: 'skeleton', x: 7.5, y: 3.5 }, { t: 'skeleton', x: 2.5, y: 6.5 }] },
      d: { map: ['##########', '#F......F#', '#........#', '#..^^^^..#', '#..^..^..#', '#..^..^..#', '#..^^^^..#', '#........#', '#F......F#', '####..####'],
        exits: { s: 'c' }, items: [{ t: 'key', x: 4.5, y: 4.5 }, { t: 'sword', x: 2.5, y: 1.5 }],
        enemies: [{ t: 'skeleton', x: 7.5, y: 7.5 }, { t: 'skeleton', x: 1.5, y: 7.5 }] },
      e: { map: ['##########', '#XX#     #', '#XX#     #', '#GG#.....#', '.........#', '.........#', '#........#', '#  ...   #', '#  ...   #', '##########'],
        exits: { w: 'c' }, dark: true, items: [], enemies: [{ t: 'skeleton', x: 6.5, y: 4.5 }, { t: 'samurai', x: 4.5, y: 6.5 }] }
    }
  },
  {
    name: 'THE SHOGUN\'S KEEP', music: 's5',
    story: ['THE HEART OF THE FORTRESS.', 'KUROKAGE\'S FINEST SAMURAI', 'GUARD THE JADE AMULET.', 'WITHOUT IT, THE SANCTUM STAYS SEALED.'],
    pal: { f1: 9, f2: 8, path: 7, wt: 10, wl: 2, wr: 8, bush: 2, bushT: 10, water: 6, waterHi: 14, accent: 7 },
    start: { room: 'a', x: 1.5, y: 4.5 },
    rooms: {
      a: { map: ['##########', '#........#', '#.|....|.#', '#........#', '#.........', '#.........', '#........#', '#.|....|.#', '#........#', '##########'],
        exits: { e: 'b' }, items: [{ t: 'apple', x: 1.5, y: 8.5 }], enemies: [{ t: 'samurai', x: 6.5, y: 5.5 }] },
      b: { map: ['####..####', '#|......|#', '#........#', '#..F..F..#', '..........', '..........', '#..F..F..#', '#........#', '#|......|#', '####..####'],
        exits: { w: 'a', n: 'c', s: 'd', e: 'e' }, items: [], enemies: [{ t: 'samurai', x: 7.5, y: 2.5 }, { t: 'archer', x: 2.5, y: 7.5 }] },
      c: { map: ['##########', '#...SS...#', '#........#', '#.      .#', '#. .... .#', '#. .... .#', '#.      .#', '#........#', '#........#', '####..####'],
        exits: { s: 'b' }, items: [{ t: 'amulet', x: 4.5, y: 4.5 }], enemies: [{ t: 'samurai', x: 1.5, y: 2.5 }, { t: 'samurai', x: 8.0, y: 7.5 }],
        hint: 'THE AMULET RESTS BEYOND THE PIT.' },
      d: { map: ['####..####', '#........#', '#.|.||.|.#', '#........#', '#.^^^^^^.#', '#........#', '#.|.||.|.#', '#........#', '#...SS...#', '##########'],
        exits: { n: 'b' }, items: [{ t: 'key', x: 4.5, y: 7.5 }, { t: 'shuriken', x: 8.5, y: 1.5 }],
        enemies: [{ t: 'archer', x: 2.5, y: 7.5 }, { t: 'archer', x: 7.5, y: 7.5 }, { t: 'samurai', x: 4.5, y: 5.5 }] },
      e: { map: ['##########', '#|....####', '#.....#XX#', '#.....#XX#', '......G..#', '......G..#', '#.....####', '#|.......#', '#........#', '##########'],
        exits: { w: 'b' }, items: [], enemies: [{ t: 'samurai', x: 3.5, y: 7.5 }, { t: 'samurai', x: 3.5, y: 2.5 }] }
    }
  },
  {
    name: 'THE HALL OF SHADOWS', music: 's6',
    story: ['KUROKAGE AWAITS.', 'THE STOLEN SCROLLS LIE', 'BEHIND HIS THRONE.', 'FOR YOUR MASTER. FOR HONOR.'],
    pal: { f1: 4, f2: 6, path: 14, wt: 14, wl: 6, wr: 4, bush: 4, bushT: 14, water: 6, waterHi: 14, accent: 7 },
    start: { room: 'a', x: 1.5, y: 4.5 },
    rooms: {
      a: { map: ['##########', '#F......F#', '#........#', '#..|..|..#', '#.........', '#.........', '#..|..|..#', '#........#', '#F......F#', '##########'],
        exits: { e: 'b' }, items: [{ t: 'apple', x: 1.5, y: 6.5 }], enemies: [{ t: 'samurai', x: 6.5, y: 2.5 }, { t: 'samurai', x: 6.5, y: 7.5 }] },
      b: { map: ['##########', '#        #', '#  ....  #', '#  .^^.  #', '....^^....', '....^^....', '#  .^^.  #', '#  ....  #', '#        #', '##########'],
        exits: { w: 'a', e: 'c' }, items: [{ t: 'shuriken', x: 3.5, y: 7.5 }], enemies: [{ t: 'archer', x: 6.5, y: 2.5 }, { t: 'samurai', x: 6.5, y: 7.5 }] },
      c: { map: ['##########', '#F..SS..F#', '#........#', '#........#', '.........A', '.........A', '#........#', '#........#', '#F......F#', '##########'],
        exits: { w: 'b', e: 'd' }, items: [{ t: 'apple', x: 2.5, y: 2.5 }],
        enemies: [{ t: 'samurai', x: 5.5, y: 2.5 }, { t: 'samurai', x: 5.5, y: 7.5 }, { t: 'archer', x: 7.5, y: 2.5 }],
        hint: 'A SEALED DOOR. IT BEARS A JADE CREST.' },
      d: { map: ['##########', '#F..SS..F#', '#........#', '#.|....|.#', '.........#', '.........#', '#.|....|.#', '#........#', '#F......F#', '##########'],
        exits: { w: 'c' }, items: [], enemies: [{ t: 'shogun', x: 6.5, y: 4.5 }], boss: true }
    }
  }
];
