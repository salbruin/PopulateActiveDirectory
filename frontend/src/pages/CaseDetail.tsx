import React from 'react';
import { useParams } from 'react-router-dom';

export default function CaseDetail() {
  const { caseId } = useParams();
  return <div><h1>Case Detail: {caseId}</h1><p>Case details and AI insights will be displayed here.</p></div>;
}
