import React, { useState, useEffect } from 'react'
import { getPayrollReports } from '../../../api/client.js'
import SectionCard       from '../../ui/SectionCard.jsx'
import Spinner           from '../../ui/Spinner.jsx'
import ErrorBanner       from '../../ui/ErrorBanner.jsx'
import SubmissionSummary from './payroll/SubmissionSummary.jsx'
import ZeroPayrollTable  from './payroll/ZeroPayrollTable.jsx'
import MissingPayrollTable from './payroll/MissingPayrollTable.jsx'

export default function PayrollReportsTab({ policyId }) {
  const [data,    setData]    = useState(null)
  const [loading, setLoading] = useState(true)
  const [error,   setError]   = useState(null)

  useEffect(() => {
    setLoading(true)
    getPayrollReports(policyId)
      .then(setData)
      .catch(e => setError(e?.response?.data?.detail ?? 'Failed to load payroll reports.'))
      .finally(() => setLoading(false))
  }, [policyId])

  if (loading) return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '40px 24px', gap: 10 }}>
      <Spinner /><span style={{ color: 'var(--color-text-faint)', fontSize: 13 }}>Loading…</span>
    </div>
  )
  if (error) return <ErrorBanner message={error} />

  return (
    <>
      <SectionCard title="Payroll Submission Summary">
        <SubmissionSummary summary={data?.summary} />
      </SectionCard>

      <ZeroPayrollTable    rows={data?.zero_payrolls} />
      <MissingPayrollTable rows={data?.missing_payrolls} />
    </>
  )
}
