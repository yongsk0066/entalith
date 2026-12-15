import library.wasm.Trace
import language.Invocation
import review.AccumulatorImage

namespace Reference
open Entalith Wasm.Trace

set_option maxRecDepth 4096

/-- These goals are independent of both public input decoders. -/
theorem session :
    Contract [113,114,105,115,116,97,108,51,50,97,49,102,55,97,95,114,117,115,116,49,49,48,48]
      [97,99,99,117,109,117,108,97,116,101] Accumulator.image
      [.pages 17, .byte 1049344 0, .call 128 2 29, .byte 1049344 29, .grow 1, .pages 18,
       .byte 1114112 0, .write 1049345 77, .call 1 1 28, .byte 1049344 28, .byte 1049345 77] :=
  verified _ _ _ _ rfl

def tiny : Nat :=
  0x12a010b01410001070b0b01002d00200b400200003a012000207f01011301150a0000726f62686769656e08000279726f6d656d06021507010001030501010170010504000102037f017f7f0260010701000000016d736100

def edge : List Event :=
  [.call 0 12 42, .byte 0 12, .trap 65535 259, .byte 65535 3, .grow 1, .call 65535 259 0,
   .write 65536 255, .call 65535 7 255, .byte 65535 7]

theorem neighbor : Contract [104,97,110,100,95,118,49] [110,101,105,103,104,98,111,114] tiny edge :=
  verified _ _ _ _ rfl

-- The same binary and trace under a different build label are a different root.
theorem relabeled : Contract [104,97,110,100,95,118,50] [110,101,105,103,104,98,111,114] tiny edge :=
  verified _ _ _ _ rfl

-- A client calling the diagnostic directly can construct malformed
-- events that the public source and goal readers already reject.
open Entalith.Language in
private def writeIssue (a v : Nat) : String :=
  let doc : Document := {
    moduleRow := default, name := "Check", profile := .wasm
    header := default, contract := default, blocks := #[], steps := #[], conclusion := none
  }
  let model : Invocation.Model :=
    ⟨⟨"neighbor", "test", [.write a v]⟩, ⟨default, #[default]⟩, tiny⟩
  (Invocation.diagnose doc model).2

#guard writeIssue 0 256 == "write value 256 exceeds 255"
#guard writeIssue 65536 0 == "write is out of bounds, address 65536 in 65536 bytes"

end Reference
