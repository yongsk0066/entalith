// Standalone measurement harness. Each build exports just one probe.
#[cfg(not(any(feature = "graph", feature = "accumulate")))]
#[unsafe(no_mangle)]
pub extern "C" fn product(a: u32, b: u32) -> u32 {
    u32::from(qristal_codec::gf_rs::gf_mul(a as u8, b as u8))
}

// The unshared wasm32 build lowers relaxed byte accesses to ordinary
// loads and stores. The exported memory makes the cell visible to a caller.
#[cfg(feature = "accumulate")]
#[unsafe(no_mangle)]
pub extern "C" fn accumulate(a: u32, b: u32) -> u32 {
    use core::sync::atomic::{AtomicU8, Ordering};
    static CELL: AtomicU8 = AtomicU8::new(0);
    let product = qristal_codec::gf_rs::gf_mul(a as u8, b as u8);
    let next = CELL.load(Ordering::Relaxed) ^ product;
    CELL.store(next, Ordering::Relaxed);
    u32::from(next)
}

// A directed triangle. The order is 0 -> 1 -> 2 -> 0.
// Each two-bit digit encodes a value in {-1, 0, 1}. The fourth digit is invalid.
#[cfg(feature = "graph")]
#[unsafe(no_mangle)]
pub extern "C" fn triangle(bits: u32) -> u32 {
    use qristal_vision::lattice_transport::optimal_face::AxisFace;
    let mut data = [0i32; 9];
    for (i, x) in data.iter_mut().enumerate() {
        *x = ((bits >> (2 * i)) & 3) as i32 - 1;
        if *x > 1 {
            return 2;
        }
    }
    let [x, y, z, a, b, c, f, g, h] = data;
    let edges = [(0, 1, a, 1), (1, 2, b, 1), (2, 0, c, 1)];
    let flow = [i64::from(f), i64::from(g), i64::from(h)];
    u32::from(AxisFace::checked(&[x, y, z], &edges, &flow).is_some())
}
