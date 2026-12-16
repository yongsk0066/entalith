// Read the chart's chosen vertex identities and the mask it received.
{
    if state.pts.len() == 25 {
        let exact = |p: &[f64; 2]| p.map(|n| {
            assert_eq!(n, f64::from(n as i32));
            n as i32
        });
        assert!(gray.iter().all(|&v| v == gray[0]));
        let pts: Vec<_> = state.pts.iter().map(exact).collect();
        let target = exact(&state.finder_rings[0].rings[0][2]);
        println!(
            "\nCORNERS [{width},{height},{},{n},{}] {:?} {:?} {:?} {:?} {:?} {:?}",
            gray[0], state.tree_conflicts,
            target, pts, best_labeled.z_int, best_labeled.vertex_ids, dz, pinned_flags.as_ref().unwrap()
        );
    }
}
