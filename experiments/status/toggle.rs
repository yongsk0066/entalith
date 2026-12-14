#![no_std]

use core::sync::atomic::{AtomicU8, Ordering};

static STATUS: AtomicU8 = AtomicU8::new(0);

#[panic_handler]
fn panic(_: &core::panic::PanicInfo<'_>) -> ! {
    loop {}
}

#[unsafe(no_mangle)]
pub extern "C" fn toggle(mask: u32, delta: u32) -> u32 {
    let before = STATUS.load(Ordering::Relaxed);
    let after = (before ^ (mask as u8)).wrapping_add(delta as u8);
    STATUS.store(after, Ordering::Relaxed);
    after.into()
}
