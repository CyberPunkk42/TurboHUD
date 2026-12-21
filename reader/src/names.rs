//! The names above the cars (`turbohud/core/carnames.py`): one frame of TSU's, read here in one go.
//!
//! In each frame TSU puts the cars where it draws them and about 1.3 ms later the camera's view follows; then all
//! stands still until the next frame. Python looked for the view's change a millisecond at a time over the pipe, a
//! trip each look, and timed it as well as Python's sleep allows. Here the view is looked at every `poll`, the
//! moment it changes is taken within a fraction of a millisecond, and the camera and every car's place are read and
//! worked out at once. The places of Unity 2021.3.27's native objects are carnames.py's (read from TSU's
//! UnityPlayer.dll on 2026-12-20).

use std::collections::HashMap;
use std::io;
use std::time::{Duration, Instant};

pub const CAMERA_MATRICES: u64 = 0x5C; // the view, then the projection: two 4x4 float matrices
pub const MATRICES_SIZE: usize = 128;
pub const VIEW_SIZE: usize = 64;
const TRANSFORM_PLACE: u64 = 0x38; // the hierarchy's address, then the transform's index in it (i32)
const HIERARCHY_ARRAYS: u64 = 0x18; // the local places' address, then the parents' indices'
const LOCAL_SIZE: u64 = 48; // translation, rotation (a quaternion), scale: four floats each
const PARENTS_MOST: usize = 16;
const FARTHEST: f64 = 100_000.0;
// A car's chain of transforms (Chains) is looked up again after this long, should Unity have put it together anew.
const CHAIN_KEPT: Duration = Duration::from_secs(1);
const SPAN_MOST: i32 = 256; // local places read in one go for a chain: more apart, each is read by itself
// Cars whose chain is checked in a frame (where its hierarchy is, two reads), in turn: the others take one read each. Checked
// every frame, 20 cars took 6 ms in Wine, as long as TSU's frame, and the last of them were read in the next one, off their
// camera: with a fast camera (TSU's camera 3) the names went off their cars by turns (the user on the Mac, 2026-12-21).
const CHECKS_PER_FRAME: usize = 2;

fn floats(bytes: &[u8]) -> Vec<f32> {
    bytes.chunks_exact(4).map(|b| f32::from_le_bytes(b.try_into().unwrap())).collect()
}

fn u64_at(bytes: &[u8], at: usize) -> u64 {
    u64::from_le_bytes(bytes[at..at + 8].try_into().unwrap())
}

fn i32_at(bytes: &[u8], at: usize) -> i32 {
    i32::from_le_bytes(bytes[at..at + 4].try_into().unwrap())
}

/// Whether the view is the bare one Unity puts in the camera for a moment (carnames.blank).
pub fn blank(view: &[u8]) -> bool {
    let v = floats(view);
    v[12..15].iter().all(|x| *x == 0.0) && [0, 5, 10].iter().all(|&i| (v[i].abs() as f64 - 1.0).abs() < 1e-6)
}

fn turned(rotation: &[f64], point: [f64; 3]) -> [f64; 3] {
    let (x, y, z, w) = (rotation[0], rotation[1], rotation[2], rotation[3]);
    let [px, py, pz] = point;
    let (tx, ty, tz) = (2.0 * (y * pz - z * py), 2.0 * (z * px - x * pz), 2.0 * (x * py - y * px));
    [px + w * tx + y * tz - z * ty, py + w * ty + z * tx - x * tz, pz + w * tz + x * ty - y * tx]
}

/// The rotation `b`, then `a`: the product a * b of two quaternions (x, y, z, w).
fn after(a: &[f64], b: &[f64; 4]) -> [f64; 4] {
    let (ax, ay, az, aw) = (a[0], a[1], a[2], a[3]);
    let [bx, by, bz, bw] = *b;
    [
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    ]
}

/// A transform in the world: its place, and its rotation (a quaternion x, y, z, w; the radar's heading).
pub type Pose = ([f64; 3], [f64; 4]);

/// The world place of the native Transform at `transform` (carnames.read_place); None where it makes no sense.
#[cfg(test)]
pub fn place(read: &dyn Fn(u64, usize) -> io::Result<Vec<u8>>, transform: u64) -> io::Result<Option<[f64; 3]>> {
    Ok(pose(read, transform)?.map(|(point, _)| point))
}

/// The world place and rotation of the native Transform at `transform`: its own, then its parents' each in turn. Read
/// afresh each time: the tests check `Chains::pose` against it.
#[cfg(test)]
pub fn pose(read: &dyn Fn(u64, usize) -> io::Result<Vec<u8>>, transform: u64) -> io::Result<Option<Pose>> {
    let head = read(transform + TRANSFORM_PLACE, 12)?;
    let (hierarchy, mut index) = (u64_at(&head, 0), i32_at(&head, 8));
    let arrays = read(hierarchy + HIERARCHY_ARRAYS, 16)?;
    let (places, parents) = (u64_at(&arrays, 0), u64_at(&arrays, 8));
    if index < 0 {
        return Ok(None);
    }
    let first: Vec<f64> =
        floats(&read(places + LOCAL_SIZE * index as u64, LOCAL_SIZE as usize)?).into_iter().map(f64::from).collect();
    let mut point = [first[0], first[1], first[2]];
    let mut rotation = [first[4], first[5], first[6], first[7]];
    for _ in 0..PARENTS_MOST {
        index = i32_at(&read(parents + 4 * index as u64, 4)?, 0);
        if index < 0 {
            return Ok(sound(point, rotation));
        }
        let local: Vec<f64> = floats(&read(places + LOCAL_SIZE * index as u64, LOCAL_SIZE as usize)?)
            .into_iter()
            .map(f64::from)
            .collect();
        let scaled = [point[0] * local[8], point[1] * local[9], point[2] * local[10]];
        let moved = turned(&local[4..8], scaled);
        point = [moved[0] + local[0], moved[1] + local[1], moved[2] + local[2]];
        rotation = after(&local[4..8], &rotation);
    }
    Ok(None)
}

/// A pose that makes sense, else None.
fn sound(point: [f64; 3], rotation: [f64; 4]) -> Option<Pose> {
    let fine = point.iter().all(|v| v.is_finite() && v.abs() < FARTHEST) && rotation.iter().all(|v| v.is_finite());
    if fine {
        Some((point, rotation))
    } else {
        None
    }
}

/// How to wait for a frame.
pub struct Pace {
    pub wait: Duration,    // for the view to change; longer, and the camera stands still
    pub poll: Duration,    // between two looks at it
    pub settled: Duration, // with a still camera: the cars the same this long are where they are drawn
    pub tries: usize,
}

/// One frame's names: the camera's matrices (128 bytes, as in memory), each car's place or None, whether the view
/// had just changed, and when it was seen to change (or the cars were read, with a still camera).
pub struct Frame {
    pub matrices: Vec<u8>,
    pub places: Vec<Option<Pose>>,
    pub changed: bool,
    pub at: Instant,
    pub reading: Duration, // from the view's change seen to the last car read (0 with a still camera)
}

/// Each car's chain of transforms, from its own up to its root, kept from frame to frame: `place` read two pieces for each
/// transform up the chain every frame, and in Wine (the Mac) each read costs a tenth of a millisecond or so, so the cars
/// took long enough to read for TSU's next frame to begin meanwhile (2026-12-21). With the chain known, a car takes
/// three reads: where its hierarchy is (to tell the chain still holds), and its chain's local places in one go.
#[derive(Default)]
pub struct Chains {
    kept: HashMap<u64, Chain>,
    turn: usize, // the first car whose chain the next frame checks
}

struct Chain {
    key: (u64, i32, u64, u64), // the hierarchy, the transform's index in it, its local places' and parents' arrays
    indices: Vec<i32>,         // the transform's own index, then each parent's up to the root
    made: Instant,
}

impl Chains {
    /// The world place and rotation of the native Transform at `transform`, as `pose` gives them. `check`: whether its
    /// chain is checked (and looked up again where it no longer holds); else a chain kept takes one read.
    pub fn pose(
        &mut self,
        read: &dyn Fn(u64, usize) -> io::Result<Vec<u8>>,
        transform: u64,
        check: bool,
    ) -> io::Result<Option<Pose>> {
        if !check && self.kept.get(&transform).is_some_and(|c| c.made.elapsed() < CHAIN_KEPT) {
            match self.chained(read, transform) {
                Ok(Some(found)) => return Ok(Some(found)),
                _ => {} // not where it was: checked below
            }
        }
        let head = read(transform + TRANSFORM_PLACE, 12)?;
        let (hierarchy, index) = (u64_at(&head, 0), i32_at(&head, 8));
        let arrays = read(hierarchy + HIERARCHY_ARRAYS, 16)?;
        let (places, parents) = (u64_at(&arrays, 0), u64_at(&arrays, 8));
        if index < 0 {
            self.kept.remove(&transform);
            return Ok(None);
        }
        let key = (hierarchy, index, places, parents);
        let fresh = self.kept.get(&transform).is_some_and(|c| c.key == key && c.made.elapsed() < CHAIN_KEPT);
        if !fresh {
            let mut indices = vec![index];
            loop {
                let parent = i32_at(&read(parents + 4 * *indices.last().unwrap() as u64, 4)?, 0);
                if parent < 0 {
                    break;
                }
                if indices.len() > PARENTS_MOST {
                    self.kept.remove(&transform);
                    return Ok(None);
                }
                indices.push(parent);
            }
            self.kept.insert(transform, Chain { key, indices, made: Instant::now() });
        }
        self.chained(read, transform)
    }

    /// The pose of a transform from its chain kept: its local places in one read where they lie close.
    fn chained(&self, read: &dyn Fn(u64, usize) -> io::Result<Vec<u8>>, transform: u64) -> io::Result<Option<Pose>> {
        let chain = &self.kept[&transform];
        let (places, indices) = (chain.key.2, &chain.indices);
        let (low, high) = (*indices.iter().min().unwrap(), *indices.iter().max().unwrap());
        let span = if high - low < SPAN_MOST {
            Some(read(places + LOCAL_SIZE * low as u64, LOCAL_SIZE as usize * (high - low + 1) as usize)?)
        } else {
            None
        };
        let local = |index: i32| -> io::Result<Vec<f64>> {
            let bytes = match &span {
                Some(span) => {
                    let at = LOCAL_SIZE as usize * (index - low) as usize;
                    span[at..at + LOCAL_SIZE as usize].to_vec()
                }
                None => read(places + LOCAL_SIZE * index as u64, LOCAL_SIZE as usize)?,
            };
            Ok(floats(&bytes).into_iter().map(f64::from).collect())
        };
        let own = local(indices[0])?;
        let mut point = [own[0], own[1], own[2]];
        let mut rotation = [own[4], own[5], own[6], own[7]];
        for &index in &indices[1..] {
            let local = local(index)?;
            let scaled = [point[0] * local[8], point[1] * local[9], point[2] * local[10]];
            let moved = turned(&local[4..8], scaled);
            point = [moved[0] + local[0], moved[1] + local[1], moved[2] + local[2]];
            rotation = after(&local[4..8], &rotation);
        }
        Ok(sound(point, rotation))
    }

    /// Forget the chains of transforms no longer asked for (the race's cars changed).
    fn keep_only(&mut self, transforms: &[u64]) {
        if self.kept.len() > transforms.len() {
            self.kept.retain(|t, _| transforms.contains(t));
        }
    }
}

fn places(
    read: &dyn Fn(u64, usize) -> io::Result<Vec<u8>>,
    transforms: &[u64],
    chains: &mut Chains,
) -> Vec<Option<Pose>> {
    chains.keep_only(transforms);
    let count = transforms.len().max(1);
    let turn = chains.turn % count;
    chains.turn = turn + CHECKS_PER_FRAME;
    transforms
        .iter()
        .enumerate()
        .map(|(i, &t)| chains.pose(read, t, (i + count - turn) % count < CHECKS_PER_FRAME).ok().flatten())
        .collect()
}

/// The next frame (CachedReader.car_names in Python): read just after the camera's view has changed or, with a still
/// camera, once the cars stay put. Err: the camera cannot be read.
pub fn frame(
    read: &dyn Fn(u64, usize) -> io::Result<Vec<u8>>,
    sleep: &mut dyn FnMut(Duration),
    camera: u64,
    transforms: &[u64],
    pace: &Pace,
    chains: &mut Chains,
) -> io::Result<Frame> {
    let view_at = camera + CAMERA_MATRICES;
    let until = Instant::now() + pace.wait;
    let mut before: Option<Vec<u8>> = None;
    loop {
        let now = Instant::now();
        // Both matrices in the same look: read again after the cars, they could be the next frame's already, as in Wine
        // (the Mac) where the cars take longer to read (2026-12-21: the names shook round the cars there).
        let matrices = read(view_at, MATRICES_SIZE)?;
        let view = &matrices[..VIEW_SIZE];
        if !blank(view) {
            if before.as_deref().is_some_and(|b| b != view) {
                let places = places(read, transforms, chains);
                return Ok(Frame { matrices, places, changed: true, at: now, reading: now.elapsed() });
            }
            before = Some(view.to_vec());
        }
        if now >= until {
            break;
        }
        sleep(pace.poll);
    }
    let mut found = places(read, transforms, chains);
    let mut at = Instant::now();
    for _ in 0..pace.tries {
        sleep(pace.settled);
        let again = places(read, transforms, chains);
        let same = again == found;
        found = again;
        at = Instant::now();
        if same {
            break;
        }
    }
    Ok(Frame { matrices: read(view_at, MATRICES_SIZE)?, places: found, changed: false, at, reading: Duration::ZERO })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::{Cell, RefCell};
    use std::collections::HashMap;

    /// Memory as a map of addresses to bytes, which a test changes as reads go by.
    struct Game {
        bytes: RefCell<HashMap<u64, u8>>,
        reads: Cell<usize>,
    }

    impl Game {
        fn new() -> Game {
            Game { bytes: RefCell::new(HashMap::new()), reads: Cell::new(0) }
        }
        fn put(&self, at: u64, data: &[u8]) {
            for (i, b) in data.iter().enumerate() {
                self.bytes.borrow_mut().insert(at + i as u64, *b);
            }
        }
        fn put_floats(&self, at: u64, values: &[f32]) {
            self.put(at, &values.iter().flat_map(|v| v.to_le_bytes()).collect::<Vec<u8>>());
        }
        fn read(&self, at: u64, size: usize) -> io::Result<Vec<u8>> {
            self.reads.set(self.reads.get() + 1);
            let bytes = self.bytes.borrow();
            (0..size as u64).map(|i| bytes.get(&(at + i)).copied().ok_or_else(|| io::Error::other("unread"))).collect()
        }
        /// A transform at 0x1000 under one parent at the world's middle turned a quarter round up (y): its own
        /// place (1, 2, 3) is then (3, 2, -1), and moved by (10, 0, 0).
        fn car(&self) {
            self.put(0x1000 + TRANSFORM_PLACE, &[0x2000u64.to_le_bytes().as_slice(), &0i32.to_le_bytes()].concat());
            self.put(0x2000 + HIERARCHY_ARRAYS, &[0x3000u64.to_le_bytes(), 0x4000u64.to_le_bytes()].concat());
            let half = std::f32::consts::FRAC_1_SQRT_2;
            self.put_floats(0x3000, &[1.0, 2.0, 3.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0, 0.0]);
            self.put_floats(0x3000 + 48, &[10.0, 0.0, 0.0, 0.0, 0.0, half, 0.0, half, 1.0, 1.0, 1.0, 0.0]);
            self.put(0x4000, &[1i32.to_le_bytes(), (-1i32).to_le_bytes()].concat());
        }
        fn view(&self, x: f32) {
            let mut matrices = vec![0.0f32; 32];
            matrices[0] = 1.0;
            matrices[5] = 1.0;
            matrices[10] = 1.0;
            matrices[15] = 1.0;
            matrices[12] = x;
            self.put_floats(0x9000 + CAMERA_MATRICES, &matrices);
        }
    }

    fn pace() -> Pace {
        Pace {
            wait: Duration::from_millis(20),
            poll: Duration::from_micros(250),
            settled: Duration::from_millis(3),
            tries: 4,
        }
    }

    #[test]
    fn a_car_under_a_turned_parent() {
        let game = Game::new();
        game.car();
        let found = place(&|a, s| game.read(a, s), 0x1000).unwrap().unwrap();
        for (got, wanted) in found.iter().zip([13.0, 2.0, -1.0]) {
            assert!((got - wanted).abs() < 1e-5, "{found:?}");
        }
    }

    #[test]
    fn a_kept_chain_gives_the_same_place_in_fewer_reads() {
        let game = Game::new();
        game.car();
        let mut chains = Chains::default();
        let read = |a: u64, s: usize| game.read(a, s);
        let wanted = pose(&read, 0x1000).unwrap();
        let before = game.reads.get();
        assert_eq!(chains.pose(&read, 0x1000, false).unwrap(), wanted); // none kept yet: looked up
        let first = game.reads.get() - before;
        game.put_floats(0x3000 + 48, &[20.0]); // the parent moved
        let before = game.reads.get();
        let (moved, _) = chains.pose(&read, 0x1000, false).unwrap().unwrap();
        assert_eq!(game.reads.get() - before, 1); // the chain's places in one go
        assert!(first > 3);
        assert!((moved[0] - 23.0).abs() < 1e-5, "{moved:?}");
        let before = game.reads.get();
        chains.pose(&read, 0x1000, true).unwrap();
        assert_eq!(game.reads.get() - before, 3); // checked: where its hierarchy is, then its places
        // Put together anew elsewhere: found once its chain is checked.
        game.put(0x1000 + TRANSFORM_PLACE, &[0x2000u64.to_le_bytes().as_slice(), &1i32.to_le_bytes()].concat());
        let (alone, _) = chains.pose(&read, 0x1000, true).unwrap().unwrap(); // now the parent itself, the root
        assert!((alone[0] - 20.0).abs() < 1e-5, "{alone:?}");
    }

    #[test]
    fn the_chains_are_checked_in_turn() {
        let game = Game::new();
        game.car();
        let read = |a: u64, s: usize| game.read(a, s);
        let mut chains = Chains::default();
        let transforms = [0x1000u64; 5];
        places(&read, &transforms, &mut chains); // all looked up the first time
        let before = game.reads.get();
        places(&read, &transforms, &mut chains);
        assert_eq!(game.reads.get() - before, 5 + 2 * CHECKS_PER_FRAME);
    }

    #[test]
    fn a_car_turned_with_its_parent() {
        // The car's own rotation is none, its parent's a quarter round up (y): the car faces +x, z turned to x.
        let game = Game::new();
        game.car();
        let (_, rotation) = pose(&|a, s| game.read(a, s), 0x1000).unwrap().unwrap();
        let forward = turned(&rotation, [0.0, 0.0, 1.0]);
        for (got, wanted) in forward.iter().zip([1.0, 0.0, 0.0]) {
            assert!((got - wanted).abs() < 1e-5, "{forward:?}");
        }
        let (_, kept) = Chains::default().pose(&|a, s| game.read(a, s), 0x1000, true).unwrap().unwrap();
        assert_eq!(kept, rotation); // the same from a kept chain
    }

    #[test]
    fn rotations_add_up_in_order() {
        let half = std::f64::consts::FRAC_1_SQRT_2;
        let up = [0.0, half, 0.0, half]; // a quarter round up (y)
        let side = [half, 0.0, 0.0, half]; // a quarter round across (x)
        let both = after(&up, &side); // across first, then up
        let point = turned(&both, [0.0, 1.0, 0.0]); // up -> across turns it to +z -> up turns +z to +x
        for (got, wanted) in point.iter().zip([1.0, 0.0, 0.0]) {
            assert!((got - wanted).abs() < 1e-9, "{point:?}");
        }
    }

    #[test]
    fn read_once_the_view_changes() {
        let game = Game::new();
        game.car();
        game.view(1.0);
        let looks = Cell::new(0);
        let mut sleep = |_: Duration| {
            looks.set(looks.get() + 1);
            if looks.get() == 3 {
                game.view(2.0); // the next frame
            }
        };
        let found = frame(&|a, s| game.read(a, s), &mut sleep, 0x9000, &[0x1000, 0x7777], &pace(), &mut Chains::default()).unwrap();
        assert!(found.changed);
        assert_eq!(looks.get(), 3);
        assert_eq!(floats(&found.matrices)[12], 2.0);
        assert!(found.places[0].is_some());
        assert_eq!(found.places[1], None); // a transform that cannot be read
    }

    #[test]
    fn the_matrices_are_those_seen_as_the_view_changed() {
        let game = Game::new();
        game.car();
        game.view(1.0);
        let looks = Cell::new(0);
        let mut sleep = |_: Duration| {
            looks.set(looks.get() + 1);
            if looks.get() == 2 {
                game.view(2.0);
            }
        };
        // The next frame's view comes while the cars are read.
        let read = |a: u64, s: usize| {
            if a == 0x1000 + TRANSFORM_PLACE {
                game.view(5.0);
            }
            game.read(a, s)
        };
        let found = frame(&read, &mut sleep, 0x9000, &[0x1000], &pace(), &mut Chains::default()).unwrap();
        assert!(found.changed);
        assert_eq!(floats(&found.matrices)[12], 2.0);
    }

    #[test]
    fn the_bare_view_is_no_new_frame() {
        let game = Game::new();
        game.car();
        game.view(1.0);
        let looks = Cell::new(0);
        let mut sleep = |_: Duration| {
            looks.set(looks.get() + 1);
            match looks.get() {
                1 => game.view(0.0), // bare: the view with no turn at the world's middle
                2 => game.view(1.0),
                4 => game.view(3.0),
                _ => {}
            }
        };
        let found = frame(&|a, s| game.read(a, s), &mut sleep, 0x9000, &[0x1000], &pace(), &mut Chains::default()).unwrap();
        assert!(found.changed);
        assert_eq!(floats(&found.matrices)[12], 3.0);
    }

    #[test]
    fn a_still_camera_waits_for_the_cars_to_stay_put() {
        let game = Game::new();
        game.car();
        game.view(1.0);
        let settles = Cell::new(0);
        let mut sleep = |pause: Duration| {
            std::thread::sleep(pause.min(Duration::from_millis(1)));
            if pause == pace().settled {
                settles.set(settles.get() + 1);
                if settles.get() == 1 {
                    game.put_floats(0x3000, &[1.5, 2.0, 3.0]); // still moving once
                }
            }
        };
        let found = frame(&|a, s| game.read(a, s), &mut sleep, 0x9000, &[0x1000], &pace(), &mut Chains::default()).unwrap();
        assert!(!found.changed);
        assert_eq!(settles.get(), 2);
    }

    #[test]
    fn no_camera_is_an_error() {
        let game = Game::new();
        assert!(frame(&|a, s| game.read(a, s), &mut |_| {}, 0x9000, &[], &pace(), &mut Chains::default()).is_err());
    }
}
