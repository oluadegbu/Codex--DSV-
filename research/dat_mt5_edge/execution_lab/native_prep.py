"""Offline compilation/isolation preparation. Cannot certify runtime or grant Gate A/B."""
import hashlib
from phase7.simulator import Blocked
from phase71.preflight import collector_source_audit

SOURCE_SHA256='4dd8f8ce2e90a36422d087806f6f5374f490ab418416b7be5d0bf1a7456b6e80'
SOURCE_GIT_BLOB='36ed923809d3e1269ee394141c809c855fa02157'


def source_manifest(source):
    audit=collector_source_audit(source)
    if audit['source_sha256']!=SOURCE_SHA256:raise Blocked('exact published source required; no silent normalization')
    return {'source_sha256':SOURCE_SHA256,'source_git_blob':SOURCE_GIT_BLOB,
            'native_compilation_verified':False,'ex5_sha256':None,'gate_a_authorized':False,'gate_b_authorized':False,
            'operational_ready':False,'next_action':'independent source/compiler/build and investor-isolation review before any Gate A request'}


def review_build_record(source,ex5,record):
    manifest=source_manifest(source)
    fields={'source_sha256','ex5_sha256','compiler_sha256','compiler_version','compile_log_sha256','independent_review_reference'}
    if type(ex5) is not bytes or not 1<=len(ex5)<=8*1024*1024 or type(record) is not dict or set(record)!=fields:raise Blocked('bounded offline build record')
    for key in ('source_sha256','ex5_sha256','compiler_sha256','compile_log_sha256'):
        h=record[key]
        if type(h) is not str or len(h)!=64 or any(c not in '0123456789abcdef' for c in h):raise Blocked('build hash')
    if record['source_sha256']!=SOURCE_SHA256 or record['ex5_sha256']!=hashlib.sha256(ex5).hexdigest():raise Blocked('source/binary artifact mismatch')
    for key in ('compiler_version','independent_review_reference'):
        if type(record[key]) is not str or not 1<=len(record[key])<=128:raise Blocked('build review metadata required')
    # Supplied hashes/references are consistency checks, not compiler provenance or native proof.
    return {**manifest,'ex5_sha256':record['ex5_sha256'],'offline_build_record_consistent':True,
            'source_to_binary_provenance_independently_verified':False,'native_execution_tested':False}
