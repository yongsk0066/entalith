// Observe the append itself, including its origin. Equal-cost parallel
// arcs cannot be distinguished by the triples in the reduced vector.
{
    if self.n() == 25 {
        let (a, b, cost) = *arcs.last().expect("missing append");
        let at = arcs.len() - 1;
        let index = e.index;
        println!("\nINSERTED [{at},{u},{index},{a},{b},{cost}]");
    }
}
