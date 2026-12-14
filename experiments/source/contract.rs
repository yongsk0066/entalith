// Carryless multiplication of the low bytes followed by long division.
pub fn remainder(a: u32, b: u32) -> u32 {
    let mut raw = 0u32;
    let mut i = 0u32;
    while i < 8 {
        if b & (1 << i) != 0 {
            raw ^= (a & 255) << i;
        }
        i += 1;
    }
    let mut j = 7u32;
    while j != 0 {
        j -= 1;
        if raw & (256 << j) != 0 {
            raw ^= 0x11d << j;
        }
    }
    raw
}

// The translation target must return normally for every pair of u32s.
pub fn agrees(a: u32, b: u32) {
    assert!(product(a, b) == remainder(a, b));
}
