use proc_macro2::Span;
use syn::LitByte;

pub fn make(raw: u8) -> LitByte {
    let index = (raw ^ (raw >> 1)).rotate_left(1) ^ 0xa5;
    LitByte::new(index, Span::call_site())
}
