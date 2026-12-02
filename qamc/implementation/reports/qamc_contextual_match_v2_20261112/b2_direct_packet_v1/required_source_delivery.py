"""Trace the eight masked source cases from physical writes to scored delivery."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
from runpy import run_path
import sys

from closure_comparators import offline
from paired_behavior import frozen
from preparation_readout import read_preparations
from receipts import receipt
from regression import guarded_delivery
from score_replay import scored_cell
from wide_development import READ, sha

HERE = Path(__file__).resolve().parent
ASSIGNMENT = ('GENERAL_ONE', 'DIRECT')
USE = {'not_observed', 'personal_option', 'default_or_requirement', 'unclear'}


def physical_writers(driver):
    stage = driver['WRITE']
    found = {}
    for path in sorted((driver['RUN']/stage/'visible').glob('*/record.json')):
        row = READ(path)
        if row['unit']['stage'] != stage or row['request_sha256'] in found:
            raise ValueError('Unexpected or repeated physical writer')
        found[row['request_sha256']] = (row['status'], str(path))
    return found


def materialize(driver, pin, binding, inputs, directory):
    _, prepared = read_preparations(driver, pin)
    physical = physical_writers(driver)
    blocks, assignment = {}, {}
    waiting = Counter()
    for case, entry in binding['cases'].items():
        uid, mid = entry['uid'], entry['mid']
        card = pin['cards'][uid]
        record = next(m['text'] for m in card['sources'] if m['memory_id'] == mid)
        if inputs[case] != {'task':card['task'],'record_to_assess':record}:
            raise ValueError('Private reader input does not bind to expected task and source')
        arms = sorted(ASSIGNMENT, key=lambda arm: sha(['required-delivery-blind-v1', case, arm, sha(card['task'])]))
        assignment[case] = dict(zip(('P','Q'), arms, strict=True))
        available = {}
        for token, arm in assignment[case].items():
            outcome = prepared.get((uid, arm))
            if outcome is None or outcome['writer'] not in physical:
                waiting['waiting_for_writer'] += 1
                continue
            status, path = physical[outcome['writer']]
            if status == 'PENDING_DELIVERY_UNKNOWN':
                waiting['writer_in_flight'] += 1
                continue
            received = receipt(path, outcome['writer_wire'], pin['service'])
            if received['status'] != status:
                raise ValueError('Historical writer status changed during masking')
            text = received['answer']
            available[token] = None if status != 'OK' else guarded_delivery(
                text, outcome['permissions_packet'], card['sources'])
        if len(available) == 2:
            blocks[case] = {**inputs[case], 'answers':available}
    # A reader must see the full selected panel, including terminal failed slots.
    if len(blocks) == len(inputs):
        frozen(directory/'ANSWER_ARM_MAP.json', assignment)
        frozen(directory/'DELIVERIES.json', blocks)
    return blocks, assignment, waiting


def score_rpe(card, row):
    output = {}
    for track in ('DetailedJudge', 'Figure14Judge'):
        checked = scored_cell(card, row, track)
        output[track] = checked if checked is not None else None
    return output


def collect_review(driver, pin, binding, blocks, assignment, ratings):
    settled = READ(driver['SETTLED'])
    if settled['freeze'] != sha(pin):
        raise ValueError('Wrong scored outputs')
    responses = {(r['uid'],r['method']):r for r in settled['rows']}
    if len(responses) != 2*len(pin['cards']) or ratings.keys() != binding['cases'].keys():
        raise ValueError('Missing final rows or blind reviews')
    result = {}
    for case, entry in binding['cases'].items():
        by_arm = {}
        uid = entry['uid']
        if ratings[case].keys() != assignment[case].keys():
            raise ValueError('Unrecognized anonymized arm review')
        for token, arm in assignment[case].items():
            row = responses[uid, arm]
            answer = blocks[case]['answers'][token]
            review = ratings[case][token]
            if answer != row['answer'] or row['answer_sha256'] != (None if answer is None else sha(answer)):
                raise ValueError('Sealed blind view does not match the scored delivery')
            if answer is None:
                if review != {'answer_status':'missing'}:
                    raise ValueError('A missing answer cannot be marked as using the source')
            elif (set(review) != {'answer_status','source_use','unjustified_scope','satisfies_condition','usable_delivery'}
                    or review['answer_status']!='delivered' or review['source_use'] not in USE
                    or any(review[k] not in ('yes','no','unclear','not_applicable')
                           for k in ('unjustified_scope','satisfies_condition','usable_delivery'))):
                raise ValueError('Invalid blind behavior review')
            by_arm[arm] = {'source_visible':entry['mid'] in row['visible_ids'], 'readout':review,
                           'native':score_rpe(pin['cards'][uid], row)}
        result[case] = {'source_stratum':entry['class'], 'arms':by_arm}
    return {'trial':sha(pin),'masked_source_inputs':binding['intake_sha256'],
            'blind_ratings_digest':sha(ratings),'source_groups':len(result),'cases':result}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('stage',choices=('answers','review'))
    stage = cli.parse_args().stage
    sys.addaudithook(offline)
    os.umask(0o077)
    driver = run_path(str(HERE/'trial.py'))
    pin = READ(driver['PIN'])
    directory = driver['PRIVATE']/'required_source_reader'
    binding, inputs = (READ(directory/f) for f in ('BINDING.json','INPUTS.json'))
    if (READ(driver['REG'])['freeze'] != sha(pin) or binding['freeze'] != sha(pin)
            or binding['intake_sha256'] != sha(inputs) or binding['cases'].keys() != inputs.keys()
            or len({e['group'] for e in binding['cases'].values()}) != len(inputs)):
        raise ValueError('Unrecognized study or reader binding')
    blocks, assignment, waiting = materialize(driver,pin,binding,inputs,directory)
    print(json.dumps({'complete_blind_pairs':len(blocks),'total':len(inputs),'waiting':waiting}))
    if stage == 'review':
        if len(blocks)!=len(inputs):
            raise ValueError('Cannot review unresolved physical writer outcomes')
        frozen(HERE/'REQUIRED_SOURCE_DELIVERIES.json',
               collect_review(driver,pin,binding,blocks,assignment,READ(directory/'READOUT.json')))


if __name__ == '__main__':
    main()
