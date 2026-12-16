// Substitute only the three high nibbles. Compare the real return with
// every hypothetical completion allowed by the storage question.
use std::io::{Read, Write};
include!("store.rs");

fn main() {
    let mut words = [0u8; 44];
    std::io::stdin().read_exact(&mut words).unwrap();
    let mut out = std::io::stdout().lock();
    out.write_all(&store(&words)).unwrap();
    for value in 0..4096u16 {
        for (slot, index) in [16, 13, 14].into_iter().enumerate() {
            words[index] = words[index] & 15 | ((value >> (4 * slot)) as u8) << 4;
        }
        out.write_all(&store(&words)).unwrap();
    }
}
