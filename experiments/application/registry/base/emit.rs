use proc_macro2::Span;
use syn::LitByte;

pub fn make(raw: u8) -> LitByte {
    LitByte::new(raw, Span::call_site())
}
