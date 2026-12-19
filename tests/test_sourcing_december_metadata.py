import unittest
from copy import deepcopy

from test_sourcing_phase3 import inputs, SETTINGS
from video_game_identity import build_identity_comparison
from sourcing_match_rules import normalize_candidate_evidence
from score_sourcing_opportunities import score_candidate
from ebay_sourcing_search import search_queries_for_seed


class DecemberMetadataTests(unittest.TestCase):
    def comparison(self,amazon,ebay,game,system,**aspects):
        seed,candidate=inputs(amazon,ebay,game_name=game,system=system)
        candidate['raw_ebay_json']['localizedAspects'].extend(
            {'name':name,'value':value} for name,value in {'Platform':system,**aspects}.items())
        result=build_identity_comparison(amazon_title=amazon,ebay_title=ebay,seed=seed,
            evidence=normalize_candidate_evidence(candidate),policy='phase3_shadow')
        return seed,candidate,result

    def test_psp_aliases_and_repeated_platform_suffix_are_not_game_names(self):
        for amazon in ['Mortal Kombat Unchained - Sony PSP [Sony PSP]','Mortal Kombat Unchained - PSP']:
            for platform in ['Sony PSP','PlayStation Portable','PSP']:
                _,_,result=self.comparison(amazon,f'Mortal Kombat Unchained {platform} Brand New Factory Sealed',
                    'Mortal Kombat Unchained','PSP')
                self.assertEqual(result['evidenceDecision']['productIdentityVerdict'],'match',result['reason'])
                self.assertEqual(result['amazon']['coreGame'],'mortal kombat unchained')
                self.assertEqual(result['ebay']['coreGame'],'mortal kombat unchained')

    def test_black_label_is_standard_packaging_and_still_compared(self):
        _,_,result=self.comparison('Shrek 2 - PlayStation 2 [PlayStation2]',
            'Shrek 2 PS2 Brand New Factory Sealed Black Label','Shrek 2','PS 2')
        self.assertEqual(result['evidenceDecision']['productIdentityVerdict'],'match',result['reason'])
        self.assertEqual(result['ebay']['edition'],'Standard')
        self.assertEqual(result['comparisons']['edition']['result'],'match')
        _,_,wrong=self.comparison('Shrek 2 Collectors Edition PS2',
            'Shrek 2 Black Label PS2','Shrek 2','PS 2')
        self.assertNotEqual(wrong['evidenceDecision']['productIdentityVerdict'],'match')

    def test_rating_in_title_and_game_name_requires_structured_corroboration(self):
        amazon='Midnight Club 3 (DUB Edition) - PlayStation 2'
        ebay='Midnight Club 3 DUB Edition PS2 E10+ Brand New Sealed'
        game='Midnight Club 3 DUB Edition E10+'
        _,_,result=self.comparison(amazon,ebay,game,'PS 2',Rating='E10+ (Everyone 10+)')
        self.assertEqual(result['evidenceDecision']['productIdentityVerdict'],'match',result['reason'])
        self.assertTrue(any(span.get('field')=='rating' for span in result['ebay']['assignedMetadata']))
        _,_,unknown=self.comparison(amazon,ebay,game,'PS 2')
        self.assertNotEqual(unknown['evidenceDecision']['productIdentityVerdict'],'match')

    def test_metadata_does_not_clear_sequel_platform_or_name_conflicts(self):
        for ebay,game,system in [
            ('Mortal Kombat Deception PSP','Mortal Kombat Deception','PSP'),
            ('Mortal Kombat Unchained PS2','Mortal Kombat Unchained','PS 2'),
        ]:
            seed,candidate=inputs('Mortal Kombat Unchained Sony PSP',ebay,game_name=game,system='PSP')
            candidate['raw_ebay_json']['localizedAspects'].append({'name':'Platform','value':system})
            result=build_identity_comparison(amazon_title=seed['amazon_title'],ebay_title=ebay,seed=seed,
                evidence=normalize_candidate_evidence(candidate),policy='phase3_shadow')
            self.assertNotEqual(result['evidenceDecision']['productIdentityVerdict'],'match')
        _,_,result=self.comparison('Metroid Other M Wii','Metroid Other M Wii','Metroid Other M','Wii',Rating='M (Mature)')
        self.assertEqual(result['amazon']['coreGame'],'metroid other m')
        self.assertEqual(result['ebay']['coreGame'],'metroid other m')

    def test_physical_condition_still_blocks_a_normalized_identity(self):
        seed,candidate,result=self.comparison('Shrek 2 PlayStation 2',
            'Shrek 2 Black Label PS2','Shrek 2','PS 2')
        self.assertEqual(result['evidenceDecision']['productIdentityVerdict'],'match')
        for prose in ['This was opened and used.','The seal is torn.']:
            row=deepcopy(candidate);row['raw_ebay_json']['description']=prose
            scored=score_candidate(row,seed,SETTINGS,{}, {},{'offline_identity_policy':'phase3_shadow'})
            self.assertNotEqual(scored['status'],'open')

    def test_compact_platform_annotation_does_not_narrow_discovery(self):
        self.assertEqual(search_queries_for_seed({'amazon_title':'Shrek 2 - PlayStation 2 [PlayStation2]'}),
                         ['shrek 2 (PlayStation 2,PS2)'])
        self.assertEqual(search_queries_for_seed({'amazon_title':'Resident Evil 4 PlayStation4'}),
                         ['resident evil 4 (PlayStation 4,PS4)'])


if __name__=='__main__':unittest.main()
