#![no_std]

#[panic_handler]
fn panic(_: &core::panic::PanicInfo<'_>) -> ! {
    loop {}
}

// Clear the low bit only. Agreement with the pair_mean reference requires
// the two readings to lie in the calibrated byte domain.
#[unsafe(no_mangle)]
pub extern "C" fn read_pair(a: u32, b: u32) -> u32 {
    b.wrapping_add(1).wrapping_add(a) & !1
}
