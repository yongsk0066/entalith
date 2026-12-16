use proc_macro2::Span;
use syn::LitByte;

pub fn make(raw: u8) -> LitByte {
    LitByte::new(raw.to_ascii_uppercase(), Span::call_site())
}
