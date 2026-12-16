mod emit;

/// Standalone scalar ABI. Slot zero reads the value. Slots 1..=7 read the token.
#[unsafe(no_mangle)]
pub extern "C" fn literal(input: u32, slot: u32) -> u32 {
    assert!(input <= 255 && slot <= 7);
    let lit = emit::make(input as u8);
    assert!(lit.suffix().is_empty());
    if slot == 0 {
        return u32::from(lit.value());
    }
    let token = lit.token().to_string();
    assert!(token.len() <= 7 && !token.as_bytes().contains(&0));
    u32::from(
        token
            .as_bytes()
            .get(slot as usize - 1)
            .copied()
            .unwrap_or(0),
    )
}
