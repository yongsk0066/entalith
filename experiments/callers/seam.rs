// Start at the real canonical cut. A flat image leaves the earlier optical
// reads without a word, so the chart reaches its own seam proposal.
#[test]
fn entalith_seam() {
    use super::{advance_chart, ChartProgress, Proposal};
    use crate::lattice_transport::{FinderAnchorRings, LatticeTransportState};
    use qristal_hal::{BudgetPolicy, BudgetTracker, FixedClock};

    for variant in 0..3 {
        let mut labels = vec![[7, 7], [8, 7], [7, 8], [8, 8]];
        labels.extend((0..21).map(|i| [i % 7, i / 7]));
        let pixel = |p: [i32; 2]| p.map(|x| 24. + 6. * f64::from(x));
        let mut edges = vec![
            (0, 1, 1, 0, 8),
            (0, 2, 0, 1, 2),
            (0, 2, 0, 1, 2),
            (1, 2, -1, 1, 2),
            (0, 3, 1, 1, if variant == 2 { 7 } else { 6 }),
            (0, 3, 1, 0, 1),
        ];
        for (j, &[x, y]) in labels.iter().enumerate().skip(4) {
            edges.push((0, j, x - 7, y - 7, 8));
        }
        // Attach occurrence IDs before the permutation. Two input records
        // are intentionally equal, even in weight and both jumps.
        let mut tagged: Vec<_> = edges.into_iter().enumerate().collect();
        if variant != 0 {
            tagged.reverse();
        }
        let rows: Vec<_> = tagged
            .iter()
            .map(|&(id, (i, j, x, y, w))| {
                [id as i64, i as i64, j as i64, i64::from(x), i64::from(y), w]
            })
            .collect();
        let state = LatticeTransportState {
            rough_n: 29,
            pitch_px: 6.,
            tl_center: [45., 45.],
            basis: [6., 0., 0., 6.],
            finder_rings: vec![FinderAnchorRings {
                role: 0,
                rings: core::array::from_fn(|r| {
                    let a = r as i32;
                    let b = 7 - a;
                    [[a, a], [b, a], [b, b], [a, b]].map(pixel)
                }),
            }],
            pts: labels.iter().copied().map(pixel).collect(),
            z_norm: labels.iter().map(|p| p.map(f64::from)).collect(),
            local_frames: vec![[1., 0., 0., 1.]; labels.len()],
            component: vec![0; labels.len()],
            tree_addresses: labels,
            edges: tagged.into_iter().map(|(_, e)| e).collect(),
            tree_conflicts: 1,
        };
        let mut progress = ChartProgress::default();
        progress.next = Proposal::Cut;
        let budget = BudgetTracker::new(&FixedClock(0), BudgetPolicy::realtime_42ms());
        let _ = advance_chart(&vec![127; 222 * 222], 222, 222, &state, &budget, &mut progress);
        let solution = &progress.solution.as_ref().expect("missed solver").repair;
        assert!(solution.dual_certified);
        assert_eq!(progress.seam.as_ref().unwrap().len(), 29 * 29);
        let cells: Vec<_> = progress
            .seam
            .as_ref()
            .expect("missed seam")
            .iter()
            .enumerate()
            .filter_map(|(i, &v)| (v == 1).then_some(i))
            .collect();
        assert!(progress.seam.as_ref().unwrap().iter().all(|&v| v <= 1));
        println!(
            "\nSEAM {variant} {:?} {:?} {:?} {:?} {:?} {:?}",
            rows,
            state.tree_addresses,
            solution.addresses,
            solution.tight_slack_u,
            solution.tight_slack_v,
            cells
        );
    }
}
