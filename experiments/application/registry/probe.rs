use std::io::{self, Write};

fn main() -> io::Result<()> {
    let mut bytes = Vec::with_capacity(2048);
    for input in 0..=255 {
        for slot in 0..=7 {
            bytes.push(u8::try_from(literal_study::literal(input, slot)).unwrap());
        }
    }
    io::stdout().lock().write_all(&bytes)
}
