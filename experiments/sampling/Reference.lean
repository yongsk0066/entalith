import library.sampling.Contract

/- A separate hand-written caller and goal. This fixture is never imported by
   the language, the auditor or the decision procedure. -/
namespace PairReference
open Entalith Entalith.Search Entalith.Sampling

def image : Image := ⟨[112,97,105,114,95,109,101,97,110],
  0x10b7103fe416a01416a01200020000e01100a00006e61656d5f7269617009000279726f6d656d060216071000010305000102037f017f7f0260010701000000016d736100⟩

def a : World := ⟨17, 1, ⟨10,10,40,40⟩, 0⟩
def twin : World := ⟨17, 2, ⟨9,10,37,40⟩, 0⟩
def rival : World := ⟨17, 3, ⟨12,12,48,48⟩, 0x11⟩
def scene : Scene := ⟨17, ⟨20,20⟩, [a,twin,rival]⟩

def paused : List Event :=
  [.take ⟨17,1,7,1⟩, .submit ⟨17,1,7,1⟩ (.split 1),
   .take ⟨17,2,7,1⟩, .submit ⟨17,2,7,1⟩ (.witness 20),
   .take ⟨17,3,9,2⟩, .cancel ⟨17,3,9,2⟩, .pause 17]

def early := paused ++ [.resume 17, .take ⟨17,4,9,2⟩, .submit ⟨17,4,9,2⟩ (.narrow [2])]

def full := paused ++ [.resume 17,
  .take ⟨17,4,9,2⟩, .submit ⟨17,4,9,2⟩ (.split 1),
  .take ⟨17,5,9,2⟩, .submit ⟨17,5,9,2⟩ (.witness 20),
  .take ⟨17,6,9,3⟩, .submit ⟨17,6,9,3⟩ .prune]

set_option maxRecDepth 8192

theorem ready : Ready image scene := calibrate image scene rfl

theorem partialCover : Evidence image scene ⟨6,.symmetric,paused⟩ :=
  cover image scene ⟨6,.symmetric,paused⟩ ready (dispatch scene ⟨6,.symmetric,paused⟩ rfl)

theorem inconclusive : response scene ⟨6,.symmetric,paused⟩ = none := rfl

-- The bounds leave more than one answer open while still disproving this one.
theorem nonempty : ¬ Contract image scene .inconsistent :=
  refuted partialCover rfl rfl

theorem pending : (play scene ⟨6,.symmetric,early⟩).toOption.map (fun s =>
    (s.work.queue, s.work.seen, s.control.credit, s.control.cancelled)) =
    some ([[twin]], [a], 2, 1) := rfl

theorem summarized : Contract image scene (.unique 0) :=
  resolve image scene ⟨6,.symmetric,early⟩ _ (cover image scene ⟨6,.symmetric,early⟩ ready (dispatch scene ⟨6,.symmetric,early⟩ rfl)) rfl

theorem exhaustive : Contract image scene (.unique 0) :=
  resolve image scene ⟨6,.symmetric,full⟩ _ (cover image scene ⟨6,.symmetric,full⟩ ready (dispatch scene ⟨6,.symmetric,full⟩ rfl)) rfl

/-- A direct pointwise argument with no assumption about the answer, queue
    or screening rule. Check the independent type against the .ent root. -/
theorem byHand : Contract image scene (.unique 0) := by
  obtain ⟨ok,mod,m,implementation⟩ := ready
  have link := refinement ok implementation
  refine ⟨ok,mod,m,implementation,Projection.exclusion ⟨a,(link a).mpr
    ⟨List.mem_cons_self,rfl⟩⟩ ?_⟩
  rintro ⟨w,feasible,diff⟩
  obtain ⟨member,hit⟩ := (link w).mp feasible
  change w ∈ [a,twin,rival] at member
  simp only [List.mem_cons,List.not_mem_nil,or_false] at member
  rcases member with rfl | rfl | rfl
  · exact diff rfl
  · exact diff rfl
  · exact Bool.noConfusion hit

end PairReference
