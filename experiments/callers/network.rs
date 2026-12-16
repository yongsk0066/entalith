// Observe the actual adjacency and reduced network before any cut test.
{
    if self.n() == 25 {
        let mut links = Vec::new();
        for u in 0..self.n() {
            for e in self.outgoing(u) {
                let (len, price) = self.terms(e.index);
                links.push([u as i64, i64::from(e.to), i64::from(e.index), len, price as i64]);
            }
        }
        let kept: Vec<_> = arcs
            .iter()
            .map(|&(x, y, cap)| [x as i64, y as i64, cap])
            .collect();
        let first: Vec<_> = self.edges.iter().map(|e| [e.residual, e.weight, e.flow]).collect();
        println!("\nNETWORK [{root},{delta},{quota}] {:?} {:?} {:?} {:?} {:?}", first, self.offsets, links, id, kept);
    }
}
