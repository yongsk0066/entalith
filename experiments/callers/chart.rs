// Included only in the pinned chart_atlas::tests module of an isolated copy.
#[test]
fn entalith_chart() {
    use super::{
        advance_chart, sample_adaptive_soft_grid, ChartAtlas, ChartProgress, LatticeChartOutcome,
        Proposal,
    };
    use crate::lattice_transport::{FinderAnchorRings, LatticeTransportState};
    use qristal_codec::{decode_soft_grid, tables::is_function_module, Version};
    use qristal_hal::{BudgetPolicy, BudgetTracker, FixedClock};
    use qristal_trace::SamplingSource;

    for text in ["Entalith join A", "Entalith join B"] {
        let (n, side, gray, truth) = render_address_fixture(text, 3, 2);
        let version = Version::new(3).unwrap();
        let labels: Vec<_> = (0..=n as i32)
            .flat_map(|y| (0..=n as i32).map(move |x| [x, y]))
            .collect();
        let pixel = |p: [i32; 2]| p.map(|z| 24. + 6. * f64::from(z));
        let state = LatticeTransportState {
            rough_n: n,
            pitch_px: 6.,
            tl_center: [45., 45.],
            basis: [6., 0., 0., 6.],
            finder_rings: vec![FinderAnchorRings {
                role: 0,
                rings: core::array::from_fn(|r| {
                    let u = r as i32;
                    let v = 7 - u;
                    [[u, u], [v, u], [v, v], [u, v]].map(pixel)
                }),
            }],
            pts: labels.iter().copied().map(pixel).collect(),
            z_norm: labels.iter().map(|p| p.map(f64::from)).collect(),
            local_frames: vec![[1., 0., 0., 1.]; labels.len()],
            component: vec![0; labels.len()],
            tree_addresses: labels,
            edges: vec![],
            tree_conflicts: 0,
        };
        // Seed only the geometry at the join proposal. Two disconnected
        // regions have opposite one-module errors along different axes.
        let offsets = [[0., 0.], [-6., 0.], [0., 6.]];
        let ids: Vec<u8> = (0..n * n)
            .map(|i| {
                if is_function_module(version, i / n, i % n) {
                    0
                } else if i % n >= 19 {
                    2
                } else if i % n >= 9 {
                    1
                } else {
                    0
                }
            })
            .collect();
        let base: Vec<_> = truth
            .iter()
            .zip(&ids)
            .map(|(p, &f)| {
                let [x, y] = offsets[f as usize];
                [p[0] + x, p[1] + y]
            })
            .collect();
        let mut progress = ChartProgress::default();
        progress.next = Proposal::Join;
        progress.seam = Some(vec![0; n * n]);
        progress.atlas = Some(ChartAtlas {
            surface: Default::default(),
            occluded: vec![0; n * n],
            residual: Default::default(),
            tangent: None,
            qr_size: n,
            facet_homographies: offsets
                .iter()
                .map(|[x, y]| [6., 0., 24. + x, 0., 6., 24. + y, 0., 0., 1.])
                .collect(),
            creases: vec![],
            cycle_closure_rank: 0,
            effective_dof: 24,
            observation_rank: 24,
            coupled_fit: false,
            rms_residual_mod: 0.,
            module_xy: base.clone(),
            module_facet: ids.clone(),
        });
        let policy = BudgetPolicy::realtime_42ms();
        let budget = BudgetTracker::new(&FixedClock(0), policy);
        let outcome = advance_chart(&gray, side, side, &state, &budget, &mut progress);
        let trace = progress.record.join.as_ref().expect("missed join");
        let LatticeChartOutcome::Decoded(hit) = outcome else {
            panic!("no hit: {trace:?}")
        };
        assert_eq!(hit.sampling, SamplingSource::Joined);
        assert_eq!(hit.stage_tag, "chart-quotient-join");
        assert_eq!(hit.facet_count, 3);
        let chart = hit.chart.as_ref().unwrap();
        assert_eq!(chart.shifts, [[1, 0], [0, -1]]);
        assert_eq!(hit.module_xy, truth);
        assert!(trace.verified_payload && !trace.complete);
        assert!(!trace.budget_stop && !trace.ledger_stop);

        // Reconstruct every likelihood from the three chosen views.
        // A new sample of the final geometry could use different thresholds.
        let mut merged = sample_adaptive_soft_grid(&gray, side, side, &base, n, None);
        for (f, &[du, dv]) in chart.shifts.iter().enumerate() {
            let xy: Vec<_> = base
                .iter()
                .map(|p| [p[0] + 6. * f64::from(du), p[1] + 6. * f64::from(dv)])
                .collect();
            let shifted = sample_adaptive_soft_grid(&gray, side, side, &xy, n, None);
            for (i, &facet) in ids.iter().enumerate() {
                if facet as usize == f + 1 {
                    merged.llr[i] = shifted.llr[i];
                }
            }
        }
        let bits = |xs: &[f32]| xs.iter().map(|x| x.to_bits()).collect::<Vec<_>>();
        assert_eq!(bits(&merged.llr), bits(&hit.soft_grid.llr));
        let again = decode_soft_grid(&merged, true).unwrap();
        assert_eq!(again.raw_bytes, hit.payload.raw_bytes);
        assert_eq!(again.data_codewords, hit.payload.data_codewords);
        assert_eq!(hit.payload.raw_bytes, text.as_bytes());
        assert!(!hit.payload.transposed);
        assert_eq!(hit.payload.mask, 2);
        assert_eq!(hit.payload.ec_level, EcLevel::M);
        assert_eq!(hit.payload.version, version);
        assert_eq!(trace.outcome, "feasible");
        assert_eq!(trace.verified, 1);
        let mut substituted = hit.payload.raw_bytes.clone();
        substituted[0] ^= 1;
        assert_ne!(again.raw_bytes, substituted);
        let coordinates: Vec<_> = hit
            .module_xy
            .iter()
            .map(|p| {
                p.map(|x| {
                    assert_eq!(f64::from(x as u8), x);
                    x as u8
                })
            })
            .collect();
        println!(
            "RETURN {:?} {:?} {:?} {:?} {:?} {:?}",
            [
                policy.deadline_us as usize,
                policy.max_hypothesis_evaluations
            ],
            [
                u8::from(hit.sampling == SamplingSource::Joined),
                hit.payload.version.0,
                hit.payload.ec_level.to_format_bits(),
                hit.payload.mask,
                u8::from(hit.payload.transposed)
            ],
            coordinates,
            bits(&hit.soft_grid.llr),
            again.data_codewords,
            again.raw_bytes
        );
        println!("RASTER {:?}", gray);
        println!(
            "CHART {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?}",
            trace.outcome,
            trace.complete,
            trace.clipped,
            trace.budget_stop,
            trace.ledger_stop,
            [
                trace.combinations,
                trace.checked,
                trace.verified,
                trace.dropped,
                trace.unverified
            ],
            chart.shifts,
            hit.payload.raw_bytes
        );
        println!("CODEWORDS {:?}", hit.payload.data_codewords);
        println!("GRID {:?}", bits(&merged.llr));
    }
}
