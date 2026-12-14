import review.Graph

namespace Graph
open Qristal.GraphFace

abbrev Edges := List (Edge Bool)
def balanceLaw (es : Edges) : Prop := balanced es
def Balanced : Prop := balanceLaw cycle

end Graph
