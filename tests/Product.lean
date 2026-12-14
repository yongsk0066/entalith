import proofs.Product

/- Ground controls for the exact byte boundary and execution distinctions. -/
namespace Product.Controls
open Entalith Wasm
set_option maxRecDepth 4096

-- Packing uses the same range check as the artifact comparison.
example : Octets.encode [] = some 1 := rfl
example : Octets.encode [1, 0] = some 65537 := rfl
example : Octets.encode [1] = some 257 := rfl
example : Octets.encode [256] = none := rfl
example : Octets.encode [0, 256, 0] = none := rfl

example : decode (image ^^^ 1) = none := rfl
example : decode (image ^^^ (1 <<< (8 * 48))) = none := rfl  -- export name
example : decode (image ^^^ (1 <<< (8 * 58))) = none := rfl  -- body length
example : decode (image ^^^ (1 <<< (8 * 63))) = none := rfl  -- unsupported constant
example : decode (image ^^^ (1 <<< (8 * 78))) = none := rfl  -- branch depth
example : decode (image ^^^ (1 <<< (8 * 134))) = none := rfl -- data length
example : decode (image + (255 <<< (8*903))) = none := rfl    -- trailing zero

-- A changed table can still decode and validate.
example : decode (image ^^^ (1 <<< (8 * 135))) = some ⟨code, segment ^^^ 1⟩ := rfl
example : ¬ FieldAt (segment ^^^ 1) 0x11D := changedTable
example : ¬ FieldAt segment 0x11B := wrongPolynomial

example : decodeOp 0x2d (Octets.pack [0, 128, 128, 128, 128, 16]) = none := rfl
example : decodeOp 0x2d (Octets.pack [0, 128, 128, 128, 128, 128, 0]) = none := rfl
example : decodeOp 0x20 (Octets.pack [3]) = none := rfl
example : decodeOp 0x36 (Octets.pack [0, 0]) = none := rfl
example : valid {code with body := [.add]} = false := rfl
example : valid {code with setup := [.const 0, .brIf]} = false := rfl
example : valid {code with finish := []} = false := rfl
example : init 16 1048576 768 segment = none := rfl
example : invoke code fresh 21 1 1 = .exhausted := rfl
example : invoke code fresh 9 256 1 = .returned 0 fresh := rfl
example : invoke code fresh 15 1 256 = .returned 0 fresh := rfl
example : invoke code ⟨0, fresh.data⟩ 22 1 1 = .trap := rfl
example : invoke code fresh 22 0xFFFFFF80 0xFFFF0102 = .returned 0x1D fresh := rfl
example : add 0xffffffff 1 = 0 := rfl
example : step fresh ⟨0, 0, 0, [0xffffffff]⟩ (.load8 1) = .trap := rfl

end Product.Controls
