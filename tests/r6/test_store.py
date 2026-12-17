import concurrent.futures
from pathlib import Path
import sqlite3
import tempfile
import unittest

import review
from pilot_r5.store import Rejected
from pilot_r6.store import initialize, ManagedStore


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state=Path(self.tmp.name)/'state'
        self.now=1900000000
        lock=review.verify_source()
        initialize(self.state,lock)
        self.store=ManagedStore(self.state,lock,lambda:self.now)
        self.admin=self.store.sign_in(self.store.fixture_ticket('admin-fixture',True),'admin')

    def session(self,alias,role='student'):
        return self.store.sign_in(self.store.fixture_ticket(alias),role)

    def teacher(self,alias,lang):
        s=self.session(alias,'teacher')
        self.store.apply(s,alias,lang,True)
        return s

    def test_ticket_atomic_and_expiry(self):
        t=self.store.fixture_ticket('learner-01')
        with self.assertRaises(Rejected):
            self.store.sign_in(t,'admin')
        s=self.store.sign_in(t,'student')
        self.assertIsNone(self.store.principal(s).identity)
        with self.assertRaises(Rejected):
            self.store.sign_in(t,'student')
        expired=self.store.fixture_ticket('learner-02')
        self.now+=901
        with self.assertRaises(Rejected):
            self.store.sign_in(expired,'student')
        self.store.logout(s)
        self.assertIsNone(self.store.principal(s))
        with self.assertRaises(Rejected):
            self.store.fixture_ticket('admin-fixture',True)

    def test_codes_roles_and_lifecycle(self):
        student=self.session('learner-01')
        with self.assertRaises(Rejected):
            self.store.new_code(student,'Demo',1,1)
        code=self.store.new_code(self.admin,'Demo',1,1)
        self.store.enroll(student,'learner-01',code)
        self.assertEqual(self.store.principal(student).identity,('learner-01','student','both'))
        with self.assertRaises(Rejected):
            self.store.enroll(self.session('learner-02'),'learner-02',code)
        with self.assertRaises(Rejected):
            self.store.apply(student,'reviewer-new','hi',True)
        self.assertNotIn(code,str(self.store.inventory(self.admin)))
        self.assertNotIn(code,(self.state/'pilot.sqlite3').read_bytes().decode('latin1'))
        self.store.lifecycle(self.admin,'learner-01','suspend')
        self.assertIsNone(self.store.principal(student))
        s=self.session('learner-01')
        self.assertIsNone(self.store.principal(s).identity)
        self.store.lifecycle(self.admin,'learner-01','restore')
        self.assertIsNotNone(self.store.principal(s).identity)
        self.store.lifecycle(self.admin,'learner-01','reset')
        self.assertIsNone(self.store.principal(s))
        s=self.session('learner-01')
        self.store.lifecycle(self.admin,'learner-01','revoke')
        self.assertIsNone(self.store.principal(s))
        with self.assertRaises(Rejected):
            self.session('learner-01')
        with self.assertRaises(Rejected):
            self.store.lifecycle(self.admin,'pilot-admin','revoke')

    def test_teacher_assignment(self):
        mr=self.teacher('teacher-mr','mr')
        hi=self.teacher('teacher-hi','hi')
        other=self.teacher('teacher-other','mr')
        self.assertIsNone(self.store.principal(mr).identity)
        self.store.decision(self.admin,'teacher-mr','mr',True)
        self.store.decision(self.admin,'teacher-hi','hi',True)
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.decision(self.admin,'teacher-other','mr',True)
        self.assertEqual(self.store.principal(other).status,'pending')
        self.assertEqual(self.store.teacher_record(('teacher-mr','teacher','mr'))['revision'],0)
        with self.assertRaises(Rejected):
            self.store.teacher_record(('teacher-mr','teacher','hi'))
        self.store.lifecycle(self.admin,'teacher-mr','suspend')
        self.store.decision(self.admin,'teacher-other','mr',True)
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.lifecycle(self.admin,'teacher-mr','restore')
        self.assertEqual(self.store.principal(hi).identity,('teacher-hi','teacher','hi'))
        denied=self.teacher('teacher-denied','hi')
        self.store.decision(self.admin,'teacher-denied','hi',False)
        self.assertEqual(self.store.principal(denied).status,'declined')

    def test_atomic_concurrent_redemption(self):
        code=self.store.new_code(self.admin,'Demo concurrent',1,1)
        sessions=[self.session('learner-'+str(i)) for i in range(8)]
        def redeem(item):
            i,session=item
            try:
                self.store.enroll(session,'learner-'+str(i),code)
                return True
            except Rejected:
                return False
        with concurrent.futures.ThreadPoolExecutor() as pool:
            self.assertEqual(sum(pool.map(redeem,enumerate(sessions))),1)
        self.assertEqual(self.store.inventory(self.admin)['codes'][0]['used'],1)

    def test_revoked_and_expired_code(self):
        c=self.store.new_code(self.admin,'Demo revoked',5,1)
        cid=self.store.inventory(self.admin)['codes'][0]['id']
        self.store.revoke_code(self.admin,cid)
        s=self.session('learner-01')
        with self.assertRaises(Rejected):
            self.store.enroll(s,'learner-01',c)
        c=self.store.new_code(self.admin,'Demo expiry',5,1)
        self.now+=86401
        s=self.session('learner-02')
        with self.assertRaises(Rejected):
            self.store.enroll(s,'learner-02',c)

    def test_separate_state_and_source(self):
        with self.assertRaises(Rejected):
            ManagedStore(self.state,'wrong')
        with self.assertRaises(FileExistsError):
            initialize(self.state,review.verify_source())
