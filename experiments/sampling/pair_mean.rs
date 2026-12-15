#![no_std]

#[panic_handler]
fn panic(_: &core::panic::PanicInfo<'_>) -> ! {
    loop {}
}

#[unsafe(no_mangle)]
pub extern "C" fn pair_mean(x: u32, y: u32) -> u32 {
    x.wrapping_add(y).wrapping_add(1) & 510
}
