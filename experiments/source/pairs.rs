//! Smoke checks for the shared translation input. The assertion in the crate
//! remains the target for universal verification.
extern crate field_study;

fn main() {
    let mut checked = 0;
    for a in 0u32..256 {
        for b in 0u32..256 {
            field_study::agrees(a, b);
            field_study::agrees(a | 0xffff_ff00, b | 0x1234_5600);
            checked += 2;
        }
    }
    assert_eq!(field_study::product(128, 2), 0x1d);
    assert_ne!(field_study::product(128, 2), 0x1b);
    println!("{checked} calls");
}
